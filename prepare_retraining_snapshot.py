"""Prepare dated training tables locally; never upload, train, or promote models."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from build_features import LAGS, make_features, read_history
from evaluate_baseline import METRICS, regression_scores

HORIZON = 24
HOLDOUT_START = pd.Timestamp('2026-10-01', tz='UTC')
HOLDOUT_END = pd.Timestamp('2026-11-01', tz='UTC')


def utc_hour(value):
    stamp = pd.Timestamp(value)
    stamp = stamp.tz_localize('UTC') if stamp.tzinfo is None else stamp.tz_convert('UTC')
    if pd.isna(stamp) or stamp != stamp.floor('h'):
        raise ValueError('Dates must be exact UTC hours.')
    return stamp


def build_tables(history, train_start, validation_start, end):
    if not train_start < validation_start < end:
        raise ValueError('Require train-start < validation-start < end.')
    footprint_start = train_start - pd.Timedelta(hours=max(LAGS))
    if footprint_start < HOLDOUT_END and end > HOLDOUT_START:
        raise ValueError('This window uses the frozen October 2026 test period. Choose a window wholly before it or after it, including feature lookback.')
    history = history.loc[(history.index >= footprint_start) & (history.index < end)].copy()
    expected = pd.date_range(footprint_start, end, inclusive='left', freq='h')
    history.index = history.index.astype(expected.dtype)
    if not history.index.equals(expected):
        raise ValueError('History must cover every hour from train-start minus 168 hours through end minus one hour.')
    features = make_features(history)
    outcomes = history[METRICS].copy()
    outcomes['rain_event'] = (history['rain_mm'] >= 0.1).astype(int)
    moving = history['wind_speed_ms'].gt(0)
    radians = np.deg2rad(history['wind_direction_deg'] % 360)
    outcomes['wind_direction_sin'] = np.sin(radians).where(moving, 0.0)
    outcomes['wind_direction_cos'] = np.cos(radians).where(moving, 0.0)
    targets = pd.DataFrame({
        f'{name}_t_plus_{h}h': outcomes[name].shift(-h)
        for h in range(1, HORIZON + 1) for name in outcomes
    }, index=history.index)
    masks = pd.DataFrame({
        f'wind_direction_valid_t_plus_{h}h': moving.astype(int).shift(-h)
        for h in range(1, HORIZON + 1)
    }, index=history.index)
    tables = {}
    for split, start, stop in [('train', train_start, validation_start), ('validation', validation_start, end)]:
        origins = features.index[(features.index >= start) & (features.index + pd.Timedelta(hours=HORIZON) < stop)]
        if len(origins) < 24:
            raise ValueError(f'{split} needs at least 24 usable hourly origins.')
        tables[f'{split}_X'] = features.loc[origins].astype('float64')
        tables[f'{split}_y'] = targets.loc[origins].astype('float64')
        tables[f'{split}_direction_mask'] = masks.loc[origins].astype('int64')
    for name, table in tables.items():
        if not np.isfinite(table.to_numpy()).all():
            raise ValueError(f'Invalid values: {name}')
    if tables['train_X'].index.max() + pd.Timedelta(hours=HORIZON) >= tables['validation_X'].index.min():
        raise ValueError('Training targets overlap validation origins.')
    scores = []
    origins = tables['validation_y'].index
    for h in range(1, HORIZON + 1):
        reference = history.loc[origins + pd.Timedelta(hours=h - 24)]
        for metric in METRICS:
            actual = tables['validation_y'][f'{metric}_t_plus_{h}h'].to_numpy()
            scores.append({'metric': metric, 'horizon_hours': h,
                           **regression_scores(actual, reference[metric].to_numpy())})
    return tables, pd.DataFrame(scores), history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', required=True, type=Path)
    parser.add_argument('--train-start', required=True)
    parser.add_argument('--validation-start', required=True)
    parser.add_argument('--end', required=True, help='Exclusive end of available outcomes, in UTC.')
    parser.add_argument('--source-kind', required=True, choices=['historical_reference', 'mixed_experimental'])
    parser.add_argument('--schema-manifest', required=True, type=Path,
                        help='Existing frozen Hopsworks manifest; used for column compatibility only.')
    parser.add_argument('--compare-existing-root', type=Path,
                        help='Optional project root for frozen-data compatibility checks.')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f'Output exists; refusing to overwrite: {args.output}')
    train_start, validation_start, end = map(utc_hour, [args.train_start, args.validation_start, args.end])
    if end > pd.Timestamp.now(tz='UTC').floor('h'):
        raise ValueError('End must not include future or incomplete current hours.')
    tables, baseline, history = build_tables(read_history(args.history), train_start, validation_start, end)
    schema = json.loads(args.schema_manifest.read_text(encoding='utf-8-sig'))
    for split in ['train', 'validation']:
        for kind in ['X', 'y']:
            entries = [g for g in schema['groups'] if g['split'] == split and g['kind'] == kind]
            if len(entries) != 1 or list(tables[f'{split}_{kind}']) != entries[0]['columns']:
                raise ValueError(f'Columns differ from the existing schema: {split}_{kind}')
    if args.compare_existing_root is not None:
        for name, actual in tables.items():
            expected = read_history(args.compare_existing_root / 'data/supervised' / f'{name}.csv')
            expected.index = expected.index.astype(actual.index.dtype)
            if not expected.index.equals(actual.index) or list(expected) != list(actual):
                raise ValueError(f'Existing table timestamps or columns differ: {name}')
            np.testing.assert_allclose(actual.to_numpy(), expected.to_numpy(), rtol=1e-8, atol=1e-8)
        expected_scores = pd.read_csv(args.compare_existing_root / 'data/evaluation/baseline_regression_by_horizon.csv')
        keys = ['metric', 'horizon_hours']
        actual_scores = baseline.set_index(keys).sort_index()
        expected_scores = expected_scores.set_index(keys).sort_index()
        if not actual_scores.index.equals(expected_scores.index):
            raise ValueError('Existing baseline metric/horizon keys differ.')
        np.testing.assert_allclose(actual_scores[['mae', 'rmse', 'r2']], expected_scores[['mae', 'rmse', 'r2']], rtol=1e-8, atol=1e-8, equal_nan=True)
        print('PASS: all six tables and baseline scores match the existing frozen outputs.')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
        stage = Path(temp) / 'snapshot'
        stage.mkdir()
        files = {}
        for name, table in {**tables, 'baseline_regression_by_horizon': baseline}.items():
            path = stage / f'{name}.csv'
            table.to_csv(path, index=name != 'baseline_regression_by_horizon', index_label='hour_utc')
            files[path.name] = {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                                'rows': len(table), 'columns': list(table)}
        manifest = {
            'format_version': 2, 'status': 'local_preparation_only',
            'train_start': train_start.isoformat(), 'validation_start': validation_start.isoformat(),
            'outcome_end_exclusive': end.isoformat(), 'horizons_hours': list(range(1, 25)),
            'source_kind_declared_by_user': args.source_kind,
            'history_slice_sha256': hashlib.sha256(history.to_csv().encode()).hexdigest(),
            'rain_threshold_mm': 0.1, 'files': files,
            'automatic_promotion_allowed': False,
            'limitations': ['Source label is user-declared, not independently verified.',
                            'This preparation manifest is not the legacy Hopsworks upload manifest.',
                            'Validation baseline scores are not a comparison with deployed models.'],
        }
        manifest['snapshot_sha256'] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
        (stage / 'snapshot_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        stage.rename(args.output)
    for name, table in tables.items():
        print(f'{name}: {len(table)} rows, {len(table.columns)} columns')
    print(f'Prepared: {args.output}')
    print('No Hopsworks upload, model training, promotion, or existing-data replacement.')


if __name__ == '__main__':
    main()
