"""Freeze and evaluate a later-period Ridge gate. Never deploy or retrain."""

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from build_features import LAGS, make_features
from compare_snapshot_models import BUNDLE, digest, ridge_predictions, score_predictions
from forecast import AgentWeatherForecaster, read_history, read_json
from sync_retraining_snapshot import read_snapshot
from train_models import METRICS, TARGET_COLUMNS

BASE = Path(__file__).resolve().parent
START = pd.Timestamp('2026-11-26', tz='UTC')
END = pd.Timestamp('2026-12-03', tz='UTC')  # Exclusive origin end.
LAST_TARGET = END - pd.Timedelta(hours=1) + pd.Timedelta(hours=24)


def seal(document):
    return hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()


def registry_files(root):
    verification = read_json(root / 'registry_verification.json')
    if (verification.get('bundle_id') != BUNDLE or verification.get('model_version') != 1
            or verification.get('files_verified') != 14):
        raise ValueError('Expected previously verified registry bundle version 1.')
    files = {str(p.relative_to(root)): digest(p) for p in root.rglob('*')
             if p.is_file() and p.name != 'registry_verification.json'}
    if len(files) != 14:
        raise ValueError('Expected exactly 14 registry bundle files.')
    return files


def decide(scores, *, metrics=('us_aqi', 'wind_speed_ms')):
    decisions = []
    for metric in metrics:
        subset = scores.loc[scores['metric'].eq(metric)]
        means = subset.groupby('method')[['mae', 'rmse']].mean()
        candidate = means.loc['ridge_candidate']
        current = means.loc['selected_models']
        baseline = means.loc['previous_day']
        passed = bool(candidate.rmse < current.rmse and candidate.rmse <= 0.95 * current.rmse
                      and candidate.rmse < baseline.rmse and candidate.rmse <= 0.95 * baseline.rmse
                      and candidate.mae <= current.mae)
        decisions.append({'metric': metric, 'eligible_for_review': passed,
                          'decision': 'eligible_for_review' if passed else 'keep_current',
                          'candidate_mean_rmse': float(candidate.rmse),
                          'current_mean_rmse': float(current.rmse),
                          'baseline_mean_rmse': float(baseline.rmse),
                          'candidate_mean_mae': float(candidate.mae),
                          'current_mean_mae': float(current.mae)})
    return decisions


def freeze(args):
    if args.policy.exists():
        raise FileExistsError('Policy already exists; keep it unchanged and use --evaluate.')
    manifest, tables = read_snapshot(args.snapshot)
    artifact = joblib.load(args.candidate / 'candidate.joblib')
    provenance = artifact['training_data_provenance']
    if provenance.get('source') != 'hopsworks' or provenance.get('snapshot_sha256') != manifest['snapshot_sha256']:
        raise ValueError('Candidate/snapshot provenance mismatch.')
    for split in ['train', 'validation']:
        index = tables[f'{split}_X'].index
        prefix = 'training' if split == 'train' else 'validation'
        if pd.Timestamp(artifact[f'{prefix}_start']) != index.min() or pd.Timestamp(artifact[f'{prefix}_end']) != index.max():
            raise ValueError('Candidate dates differ from snapshot.')
        if index.max() + pd.Timedelta(hours=24) >= START:
            raise ValueError('Candidate training/tuning outcomes overlap gate period.')
    policy = {
        'format_version': 1, 'created_at_utc': datetime.now(UTC).isoformat(),
        'candidate_path': str(args.candidate.resolve()), 'candidate_sha256': digest(args.candidate / 'candidate.joblib'),
        'snapshot_sha256': manifest['snapshot_sha256'],
        'model_root': str(args.model_root.resolve()), 'registry_bundle_id': BUNDLE,
        'model_file_sha256': registry_files(args.model_root),
        'original_history': str(args.original_history.resolve()), 'original_history_sha256': digest(args.original_history),
        'forecast_code_sha256': digest(BASE / 'forecast.py'),
        'feature_code_sha256': digest(BASE / 'build_features.py'),
        'comparison_code_sha256': digest(BASE / 'compare_snapshot_models.py'),
        'gate_code_sha256': digest(Path(__file__)),
        'origin_start': START.isoformat(), 'origin_end_exclusive': END.isoformat(),
        'last_required_target': LAST_TARGET.isoformat(), 'required_origins': 168,
        'metrics': ['us_aqi', 'wind_speed_ms'], 'minimum_relative_rmse_improvement': 0.05,
        'mae_rule': 'candidate_mean_horizon_mae <= current_mean_horizon_mae',
        'auto_deploy': False,
    }
    policy['policy_sha256'] = seal(policy)
    args.policy.parent.mkdir(parents=True, exist_ok=True)
    with args.policy.open('x', encoding='utf-8') as handle:
        json.dump(policy, handle, indent=2)
    print(f'FROZEN: {args.policy}')
    print('Evaluation origins: November 26 through December 2 inclusive (168 hours).')
    print('Reference outcomes required through December 3, 23:00 UTC.')
    print('Candidate and incumbent file hashes frozen. No evaluation or deployment performed.')


def evaluate(args):
    policy = read_json(args.policy)
    original_seal = policy.pop('policy_sha256')
    if seal(policy) != original_seal:
        raise ValueError('Frozen policy was edited.')
    if (policy['origin_start'] != START.isoformat() or policy['origin_end_exclusive'] != END.isoformat()
            or policy['metrics'] != ['us_aqi', 'wind_speed_ms'] or policy['minimum_relative_rmse_improvement'] != 0.05):
        raise ValueError('Unexpected gate rules.')
    artifact_path = Path(policy['candidate_path']) / 'candidate.joblib'
    checks = [(artifact_path, policy['candidate_sha256']),
              (Path(policy['original_history']), policy['original_history_sha256']),
              (BASE / 'forecast.py', policy['forecast_code_sha256']),
              (BASE / 'build_features.py', policy['feature_code_sha256']),
              (BASE / 'compare_snapshot_models.py', policy['comparison_code_sha256']),
              (Path(__file__), policy['gate_code_sha256'])]
    for path, expected in checks:
        if digest(path) != expected:
            raise ValueError(f'Frozen input changed: {path}')
    root = Path(policy['model_root'])
    if registry_files(root) != policy['model_file_sha256']:
        raise ValueError('Frozen incumbent bundle changed.')
    reference = read_history(args.reference_history)
    reference.index = reference.index.astype('datetime64[ns, UTC]')
    first_needed = START - pd.Timedelta(hours=max(LAGS))
    expected = pd.date_range(first_needed, LAST_TARGET, freq='h')
    required = ['temperature_c', 'humidity_pct', 'precipitation_mm', 'rain_mm',
                'wind_speed_ms', 'wind_direction_deg', 'us_aqi', 'pm2_5_ug_m3', 'pm10_ug_m3', 'uv_index']
    missing_hours = expected.difference(reference.index)
    values = reference.reindex(expected).reindex(columns=required).apply(pd.to_numeric, errors='coerce')
    out = BASE / 'data/evaluation' / ('promotion_gate_' + datetime.now(UTC).strftime('%Y%m%dT%H%M%S%f'))
    out.mkdir(parents=True, exist_ok=False)
    report = {'policy_sha256': original_seal, 'auto_deploy': False,
              'reference_file_sha256': digest(args.reference_history),
              'last_required_target': LAST_TARGET.isoformat()}
    invalid_values = int((~np.isfinite(values.to_numpy(dtype=float))).sum())
    if len(missing_hours) or invalid_values:
        report.update(status='pending_data', missing_hours=len(missing_hours), missing_or_invalid_metric_values=invalid_values)
        (out / 'gate_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(f'PENDING DATA: {len(missing_hours)} missing hours; {invalid_values} missing/invalid metric values.')
        print(f'Need complete reference data through {LAST_TARGET}.')
        print(f'Report: {out / "gate_report.json"}')
        return
    for column, label in [('weather_source', 'open_meteo_era5'), ('weather_data_type', 'reanalysis'),
                          ('air_source', 'open_meteo_cams_global'), ('air_data_type', 'modelled_estimate')]:
        if column not in reference or not reference.loc[expected, column].eq(label).all():
            raise ValueError(f'Reference provenance mismatch: {column}')
    old = read_history(Path(policy['original_history']))
    old.index = old.index.astype(reference.index.dtype)
    history = pd.concat([old.loc[old.index < reference.index.min()], reference]).sort_index()
    origins = pd.date_range(START, END, inclusive='left', freq='h')
    x = make_features(history).loc[origins]
    forecaster = AgentWeatherForecaster(project_dir=root)
    spec = read_json(forecaster.folder('temperature_c') / 'model_specification.json')
    original_train = read_history(root / 'data/splits/train.csv').loc[spec['training_start']:spec['training_end'], 'temperature_c']
    actual_train = history.loc[spec['training_start']:spec['training_end'], 'temperature_c']
    if not actual_train.index.equals(original_train.index.astype(actual_train.index.dtype)):
        raise ValueError('SARIMAX training timestamps differ.')
    np.testing.assert_allclose(actual_train, original_train, rtol=1e-10, atol=1e-10)
    candidate = ridge_predictions(joblib.load(artifact_path), x)
    actual = pd.DataFrame(index=origins, columns=TARGET_COLUMNS, dtype=float)
    baseline = actual.copy()
    selected = actual.copy()
    for h in range(1, 25):
        for metric in METRICS:
            col = f'{metric}_t_plus_{h}h'
            actual[col] = history.loc[origins + pd.Timedelta(hours=h), metric].to_numpy()
            baseline[col] = history.loc[origins + pd.Timedelta(hours=h - 24), metric].to_numpy()
    for count, origin in enumerate(origins, 1):
        print(f'Gate forecast {count}/168: {origin}', flush=True)
        result = forecaster.forecast(origin, x.loc[[origin]], history.loc[:origin]).sort_values('horizon_hours')
        if result['horizon_hours'].tolist() != list(range(1, 25)):
            raise ValueError('Unexpected horizons.')
        for metric in METRICS:
            selected.loc[origin, [f'{metric}_t_plus_{h}h' for h in range(1, 25)]] = result[metric].to_numpy()
    scores = score_predictions(actual, candidate, selected, baseline)
    scores = scores.loc[scores.metric.isin(policy['metrics'])]
    scores.to_csv(out / 'scores_by_horizon.csv', index=False)
    decisions = decide(scores)
    report.update(status='evaluated', origins_scored=168, decisions=decisions,
                  limitations=['Retrospective ERA5/CAMS comparison; not station truth or live-input accuracy.',
                               'Publication delays are not simulated. Overlapping horizons are not independent.',
                               'Five percent is a project threshold, not a statistical significance test.',
                               'A pass allows review only; it does not promote or upload models.'])
    (out / 'gate_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(pd.DataFrame(decisions).to_string(index=False))
    print(f'Saved to: {out}')
    print('No models trained, uploaded or deployed. Do not retune using this gate period.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--freeze', action='store_true')
    mode.add_argument('--evaluate', action='store_true')
    parser.add_argument('--policy', type=Path, default=BASE / 'data/evaluation_policies/ridge_nov26_dec02.json')
    parser.add_argument('--snapshot', type=Path, default=BASE / 'data/retraining_snapshots/november_reference_v2')
    parser.add_argument('--candidate', type=Path, default=BASE / 'data/models/ridge_tuned_20261203T170424896427')
    parser.add_argument('--model-root', type=Path, default=BASE / 'data/registry_cache/selected_bundle_v1_57cd718d97001c64')
    parser.add_argument('--original-history', type=Path, default=BASE / 'data/historical/historical_hourly_2025-11_2026-10.csv')
    parser.add_argument('--reference-history', type=Path)
    args = parser.parse_args()
    if args.freeze:
        freeze(args)
    else:
        if args.reference_history is None:
            parser.error('--reference-history is required with --evaluate')
        evaluate(args)


if __name__ == '__main__':
    main()
