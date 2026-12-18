"""Diagnostic Ridge versus pinned registry-model comparison; never promote."""

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from build_features import LAGS, make_features
from forecast import AgentWeatherForecaster, read_history, read_json
from sync_retraining_snapshot import read_snapshot
from train_models import METRICS, TARGET_COLUMNS

BUNDLE = '57cd718d97001c64ff796e051385176a771858302f0df24d1398df1659183aaf'
BASE = Path(__file__).resolve().parent


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def ridge_predictions(artifact, x):
    if artifact['sklearn_version'] != sklearn.__version__:
        raise ValueError('Use the same scikit-learn version as candidate training.')
    if artifact['feature_columns'] != list(x) or artifact['target_columns'] != TARGET_COLUMNS:
        raise ValueError('Candidate feature/target order differs.')
    predictions = {}
    for alpha in set(artifact['selected_alpha_by_metric'].values()):
        predictions[alpha] = pd.DataFrame(artifact['pipelines_by_alpha'][alpha].predict(x), index=x.index, columns=TARGET_COLUMNS)
    result = pd.DataFrame(index=x.index, columns=TARGET_COLUMNS, dtype=float)
    for metric in METRICS:
        cols = [f'{metric}_t_plus_{h}h' for h in range(1, 25)]
        values = predictions[artifact['selected_alpha_by_metric'][metric]][cols]
        lower, upper = artifact['bounds'][metric]
        result[cols] = values.clip(lower=lower, upper=upper)
    if not np.isfinite(result.to_numpy()).all():
        raise ValueError('Invalid candidate predictions.')
    return result


def score_predictions(actual, candidate, selected, baseline, metrics=METRICS):
    rows = []
    for metric in metrics:
        for h in range(1, 25):
            col = f'{metric}_t_plus_{h}h'
            for method, predictions in [('ridge_candidate', candidate), ('selected_models', selected), ('previous_day', baseline)]:
                values = predictions[col].to_numpy(dtype=float)
                truth = actual[col].to_numpy(dtype=float)
                if not np.isfinite(values).all() or not np.isfinite(truth).all():
                    raise ValueError('Non-finite comparison values.')
                error = values - truth
                rows.append({'metric': metric, 'horizon_hours': h, 'method': method,
                             'origins_scored': len(truth), 'mae': float(np.mean(np.abs(error))),
                             'rmse': float(np.sqrt(np.mean(error ** 2)))})
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--reference-history', required=True, type=Path)
    parser.add_argument('--original-history', type=Path, default=BASE / 'data/historical/historical_hourly_2025-11_2026-10.csv')
    parser.add_argument('--model-root', type=Path, default=BASE / 'data/registry_cache/selected_bundle_v1_57cd718d97001c64')
    args = parser.parse_args()
    manifest, tables = read_snapshot(args.snapshot)
    verification = read_json(args.model_root / 'registry_verification.json')
    if verification.get('bundle_id') != BUNDLE or verification.get('model_version') != 1 or verification.get('files_verified') != 14:
        raise ValueError('Expected the previously verified registry bundle version 1.')
    forecaster = AgentWeatherForecaster(project_dir=args.model_root)
    if forecaster.plan != read_json(BASE / 'evaluation_plan.json'):
        raise ValueError('Registry and project plans differ.')
    files = {'evaluation_plan.json', 'data/splits/train.csv'}
    for choice in forecaster.plan['selected_models'].values():
        folder = choice['directory']
        if choice['model'] == 'sarimax':
            names = ['model_specification.json']
        elif choice['model'] == 'lstm':
            names = ['candidate.keras', 'metadata.json']
        else:
            names = ['candidate.joblib']
            if (args.model_root / folder / 'metadata.json').exists():
                names.append('metadata.json')
        files.update(str(Path(folder) / name) for name in names)
    if len(files) != 14:
        raise ValueError('Unexpected registry bundle file set.')
    hashes = {}
    for relative in sorted(files):
        current = digest(args.model_root / relative)
        if current != digest(BASE / relative):
            raise ValueError(f'Registry and original file differ: {relative}')
        hashes[relative] = current
    candidate_path = args.candidate / 'candidate.joblib'
    candidate_hash = digest(candidate_path)
    artifact = joblib.load(candidate_path)  # Only use your own locally generated artifact.
    provenance = artifact['training_data_provenance']
    if provenance.get('source') != 'hopsworks' or provenance.get('snapshot_sha256') != manifest['snapshot_sha256']:
        raise ValueError('Candidate was not trained from this Hopsworks snapshot.')
    x = tables['validation_X']
    y = tables['validation_y'].loc[:, TARGET_COLUMNS]
    for key, expected in [('training_start', tables['train_X'].index.min()), ('training_end', tables['train_X'].index.max()), ('validation_start', x.index.min()), ('validation_end', x.index.max())]:
        if pd.Timestamp(artifact[key]) != expected:
            raise ValueError(f'Candidate date mismatch: {key}')
    reference = read_history(args.reference_history)
    reference.index = reference.index.astype(x.index.dtype)
    footprint = pd.Timestamp(manifest['train_start']) - pd.Timedelta(hours=max(LAGS))
    subset = reference.loc[(reference.index >= footprint) & (reference.index < pd.Timestamp(manifest['outcome_end_exclusive']))]
    if hashlib.sha256(subset.to_csv().encode()).hexdigest() != manifest['history_slice_sha256']:
        raise ValueError('Reference history differs from snapshot preparation.')
    old = read_history(args.original_history)
    old.index = old.index.astype(x.index.dtype)
    history = pd.concat([old.loc[old.index < reference.index.min()], reference]).sort_index()
    rebuilt = make_features(history).loc[x.index]
    if list(rebuilt) != list(x):
        raise ValueError('Feature schema mismatch.')
    np.testing.assert_allclose(rebuilt.to_numpy(), x.to_numpy(), rtol=1e-8, atol=1e-8)
    spec = read_json(forecaster.folder('temperature_c') / 'model_specification.json')
    expected = read_history(args.model_root / 'data/splits/train.csv').loc[spec['training_start']:spec['training_end'], 'temperature_c']
    actual = history.loc[spec['training_start']:spec['training_end'], 'temperature_c']
    if not actual.index.equals(expected.index.astype(actual.index.dtype)):
        raise ValueError('SARIMAX training dates differ.')
    np.testing.assert_allclose(actual, expected, rtol=1e-10, atol=1e-10)
    baseline = pd.DataFrame(index=x.index, columns=TARGET_COLUMNS, dtype=float)
    for h in range(1, 25):
        for metric in METRICS:
            col = f'{metric}_t_plus_{h}h'
            np.testing.assert_allclose(y[col], history.loc[x.index + pd.Timedelta(hours=h), metric], rtol=0, atol=1e-9)
            baseline[col] = history.loc[x.index + pd.Timedelta(hours=h - 24), metric].to_numpy()
    candidate = ridge_predictions(artifact, x)
    saved = read_history(args.candidate / 'selected_ridge_validation_predictions.csv')
    if not saved.index.astype(x.index.dtype).equals(x.index) or list(saved) != TARGET_COLUMNS:
        raise ValueError('Saved candidate predictions have unexpected timestamps or columns.')
    np.testing.assert_allclose(candidate.to_numpy(), saved.to_numpy(), rtol=1e-8, atol=1e-8)
    selected = pd.DataFrame(index=x.index, columns=TARGET_COLUMNS, dtype=float)
    for count, origin in enumerate(x.index, 1):
        print(f'Forecast {count}/{len(x)}: {origin}', flush=True)
        prediction = forecaster.forecast(origin, x.loc[[origin]], history.loc[:origin]).sort_values('horizon_hours')
        if prediction['horizon_hours'].tolist() != list(range(1, 25)):
            raise ValueError('Unexpected forecast horizons.')
        for metric in METRICS:
            for h, value in enumerate(prediction[metric].to_numpy(), 1):
                selected.loc[origin, f'{metric}_t_plus_{h}h'] = value
    scores = score_predictions(y, candidate, selected, baseline)
    summary = scores.groupby(['metric', 'method'], sort=False)[['mae', 'rmse']].mean().reset_index()
    summary = summary.rename(columns={'mae': 'mean_horizon_mae', 'rmse': 'mean_horizon_rmse'})
    out = BASE / 'data/evaluation' / ('snapshot_comparison_' + datetime.now(UTC).strftime('%Y%m%dT%H%M%S%f'))
    out.mkdir(parents=True, exist_ok=False)
    scores.to_csv(out / 'scores_by_horizon.csv', index=False)
    summary.to_csv(out / 'summary.csv', index=False)
    selected.to_csv(out / 'selected_model_predictions.csv', index_label='hour_utc')
    report = {'status': 'diagnostic_only', 'promotion_allowed': False, 'snapshot_sha256': manifest['snapshot_sha256'],
              'candidate_sha256': candidate_hash, 'registry_bundle_id': BUNDLE, 'model_file_sha256': hashes,
              'origins_scored': len(x), 'first_origin': x.index.min().isoformat(), 'last_origin': x.index.max().isoformat(),
              'forecast_code_sha256': digest(BASE / 'forecast.py'),
              'limitations': ['Ridge alpha was selected on these validation hours; not an independent promotion test.',
                              'ERA5/CAMS references are not station truth; reference publication delays are not simulated.',
                              'October history is used only for fixed SARIMAX state updates; October is not scored or used to fit Ridge.',
                              'Six continuous metrics compared; rain probability and wind direction are outside Ridge candidate scope.',
                              'Overlapping hourly forecast windows are not independent.']}
    (out / 'comparison_metadata.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(summary.round(4).to_string(index=False))
    print(f'Saved to: {out}')
    print('No training, registry upload, promotion, or dashboard change.')


if __name__ == '__main__':
    main()
