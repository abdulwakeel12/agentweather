"""Evaluate trusted daily candidates on previously unseen reference outcomes."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from build_features import LAGS, make_features
from check_ridge_promotion import decide, registry_files
from compare_snapshot_models import digest, ridge_predictions, score_predictions
from forecast import AgentWeatherForecaster, read_history, read_json
from train_models import METRICS, TARGET_COLUMNS

ELIGIBLE = ('us_aqi', 'wind_speed_ms')


def window(end):
    # Last tuning origin needs its +24h label. Start one hour after that label.
    end = pd.Timestamp(end)
    if end.tz is None or end != end.floor('h'):
        raise ValueError('Expected an aware, hourly validation end')
    return pd.date_range(end.tz_convert('UTC') + pd.Timedelta(hours=25),
                         periods=168, freq='h')


def choose(scores, *, full_review=False):
    metrics = ELIGIBLE + ('temperature_c', 'humidity_pct') if full_review else ELIGIBLE
    scores = scores.loc[scores.metric.isin(metrics)]
    keys = ['metric', 'method', 'horizon_hours']
    expected = pd.MultiIndex.from_product(
        [metrics, ['ridge_candidate', 'selected_models', 'previous_day'], range(1, 25)])
    actual = pd.MultiIndex.from_frame(scores[keys])
    values = scores[['mae', 'rmse']].to_numpy(float)
    if (not actual.is_unique or len(actual) != len(expected) or len(expected.difference(actual))
            or not scores.origins_scored.eq(168).all()
            or not np.isfinite(values).all() or (values < 0).any()):
        raise ValueError('Incomplete or invalid holdout scores')
    return decide(scores, metrics=metrics)


class SelectedForecast:
    """Local overlay. The verified registry bundle stays immutable."""
    def __init__(self, incumbent, candidate, winners):
        if not set(winners).issubset(ELIGIBLE):
            raise ValueError('Unsupported replacement')
        self.incumbent, self.candidate, self.winners = incumbent, candidate, winners

    def forecast(self, origin, features, history):
        result = self.incumbent.forecast(origin, features, history).copy()
        if self.winners:
            pred = ridge_predictions(self.candidate, features)
            if result.horizon_hours.tolist() != list(range(1, 25)):
                raise ValueError('Unexpected horizons')
            for metric in self.winners:
                result[metric] = [pred[f'{metric}_t_plus_{h}h'].iloc[0] for h in range(1, 25)]
                result[metric + '_model'] = 'ridge'
        return result


def load_selected(path):
    plan = read_json(Path(path))
    root, candidate = Path(plan['root']), Path(plan['candidate'])
    if registry_files(root) != plan['files'] or digest(candidate) != plan['sha256']:
        raise ValueError('Selection inputs changed')
    return SelectedForecast(AgentWeatherForecaster(root), joblib.load(candidate), plan['winners'])


def run(status_file, root, history_file, output, *, eligible_only=False):
    status = read_json(status_file)

    if status['status'] != 'candidate_saved':
        raise ValueError('Expected a successful daily training run')

    candidate = Path(status['candidate']).resolve() / 'candidate.joblib'

    return _evaluate(
        candidate,
        status['candidate_sha256'],
        root,
        history_file,
        output,
        eligible_only=eligible_only,
        diagnostic=False
    )


def diagnose(candidate, expected_sha256, root, history_file, output):
    """Score a trusted local artifact without producing a selection file."""
    return _evaluate(candidate, expected_sha256, root, history_file, output,
                     eligible_only=False, diagnostic=True)


def _evaluate(candidate, expected_sha256, root, history_file, output, *, eligible_only, diagnostic):
    if digest(candidate) != expected_sha256:
        raise ValueError('Candidate changed')
    if diagnostic and output.exists():
        raise FileExistsError(output)
    model = joblib.load(candidate)
    if model['training_data_provenance']['source'] != 'hopsworks':
        raise ValueError('Expected Hopsworks training data')
    origins = window(model['validation_end'])
    required = pd.date_range(origins[0] - pd.Timedelta(hours=max(LAGS)),
                             origins[-1] + pd.Timedelta(hours=24), freq='h')
    history = read_history(history_file)
    if not history.index.is_unique or len(required.difference(history.index)):
        raise ValueError(f'Need complete hourly history from {required[0]} through {required[-1]}')
    for field, value in [('weather_source','open_meteo_era5'), ('air_source','open_meteo_cams_global')]:
        if not history.loc[required, field].eq(value).all():
            raise ValueError('Wrong reference source')
    files = registry_files(root)
    incumbent = AgentWeatherForecaster(root)
    x = make_features(history.loc[required]).loc[origins]
    # SARIMAX needs the original training interval plus every hour to the gate.
    spec = root / 'data/splits/train.csv'
    if not eligible_only and spec.exists():
        train = read_history(spec)
        if 'temperature_c' not in train:
            raise ValueError('Missing original temperature series')
        missing = train.index.difference(history.index)
        if len(missing):
            history = pd.concat([train.loc[missing], history]).sort_index()
        np.testing.assert_allclose(history.loc[train.index, 'temperature_c'],
                                   train['temperature_c'], rtol=1e-10, atol=1e-10)
        span = pd.date_range(train.index.min(), origins[-1], freq='h')
        if len(span.difference(history.index)):
            raise ValueError('Include uninterrupted history from original SARIMAX training through holdout')
    import ridge_registry as registry
    incumbent_ref = registry.pointer() if eligible_only else None
    overrides = registry.active() if incumbent_ref else {}
    proposed = ridge_predictions(model, x)
    actual = pd.DataFrame(index=origins, columns=TARGET_COLUMNS, dtype=float)
    baseline, current = actual.copy(), actual.copy()
    metrics = ELIGIBLE if eligible_only else METRICS
    for h in range(1, 25):
        for metric in metrics:
            col = f'{metric}_t_plus_{h}h'
            actual[col] = history.loc[origins + pd.Timedelta(hours=h), metric].to_numpy()
            baseline[col] = history.loc[origins + pd.Timedelta(hours=h-24), metric].to_numpy()
    for i, origin in enumerate(origins):
        if diagnostic and i % 24 == 0:
            print(f'Offline comparison: {i}/{len(origins)} origins complete', flush=True)
        options = dict(evaluation_only=True) if eligible_only else {}
        result = incumbent.forecast(origin, x.loc[[origin]], history.loc[:origin], **options)
        if result.horizon_hours.tolist() != list(range(1, 25)):
            raise ValueError('Unexpected horizons')
        registry.overlay(result, x.loc[[origin]], overrides)
        for metric in metrics:
            current.loc[origin, [f'{metric}_t_plus_{h}h' for h in range(1,25)]] = result[metric].to_numpy()
    scores = score_predictions(actual, proposed, current, baseline, metrics=metrics)
    if diagnostic:
        review = choose(scores, full_review=True)
        report = dict(diagnostic_only=True, deployed=False, candidate_sha256=expected_sha256,
                      history_sha256=digest(history_file), bundle_files=files,
                      start=str(origins[0]), end=str(origins[-1]), comparisons=review)
        output.mkdir(parents=True, exist_ok=False)
        scores.to_csv(output / 'diagnostic_scores.csv', index=False)
        (output / 'diagnostic.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(pd.DataFrame(review).to_string(index=False))
        print('Diagnostic only. No selection or deployment.')
        return
    decisions = choose(scores)
    plan = dict(incumbent=incumbent_ref, root=str(root.resolve()), files=files, candidate=str(candidate),
                sha256=expected_sha256, history_sha256=digest(history_file),
                start=str(origins[0]), end=str(origins[-1]), decisions=decisions,
                winners=[d['metric'] for d in decisions if d['eligible_for_review']])
    if not eligible_only:
        # Diagnostic only. Keep the daily winners and registry policy unchanged.
        plan['offline_review'] = choose(scores, full_review=True)
        print('Offline review only:', plan['offline_review'])
    output.mkdir(parents=True, exist_ok=False)
    scores.to_csv(output / 'scores.csv', index=False)
    (output / 'selection.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    print('Local Ridge replacements:', plan['winners'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('status_file', 'root', 'history_file', 'output'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--diagnostic-sha256', metavar='SHA256',
                        help='Use a trusted local candidate.joblib instead of status_file. Scores only.')
    args = parser.parse_args()
    if args.diagnostic_sha256 is None:
        run(args.status_file, args.root, args.history_file, args.output)
    else:
        diagnose(args.status_file, args.diagnostic_sha256, args.root, args.history_file, args.output)
