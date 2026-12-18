"""Check the exact hourly model input. Hopsworks access requires --upload."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from build_features import make_features, read_history

GROUP = 'aw_karachi_hourly_features'
SCHEMA = Path(__file__).resolve().parent / 'config/retraining_schema.json'


def build(run):
    log = json.loads((run / 'execution_log.json').read_bytes())
    if log['status'] != 'success' or log['run_id'] != run.name:
        raise ValueError('Expected a successful, matching forecast run')
    path = run / 'input_history.csv'
    if hashlib.sha256(path.read_bytes()).hexdigest() != log['input_history_sha256']:
        raise ValueError('Input history checksum mismatch')
    history = read_history(path)
    features = read_history(run / 'features.csv')
    cutoff = pd.Timestamp(log['input_cutoff_utc'])
    if (cutoff.tz is None or cutoff != history.index.max() or len(features) != 1
            or features.index[0] != cutoff or cutoff > pd.Timestamp(log['generated_at_utc'])):
        raise ValueError('Forecast did not use the latest available history hour')
    schema = next(g['columns'] for g in json.loads(SCHEMA.read_bytes())['groups']
                  if g['split'] == 'train' and g['kind'] == 'X')
    rebuilt = make_features(history).tail(1)
    if len(schema) != 147 or list(features) != schema or list(rebuilt) != schema:
        raise ValueError('Feature schema differs from training')
    if not np.allclose(features.to_numpy(float), rebuilt.to_numpy(float), rtol=1e-9, atol=1e-8):
        raise ValueError('Saved feature values differ from recomputed inputs')
    row = features.astype('float64').reset_index(drop=True)
    row.insert(0, 'hour_utc', [cutoff.tz_convert('UTC').tz_localize(None)])
    row.insert(0, 'record_id', ['karachi_' + cutoff.tz_convert('UTC').strftime('%Y%m%d%H')])
    row['run_id'] = run.name
    for key in ('weather_source','air_source'):
        value = history.loc[cutoff, key]
        if not isinstance(value, str) or not value.strip():
            raise ValueError('Missing source provenance')
        row[key] = value
    local = cutoff.tz_convert('Asia/Karachi')
    row['local_hour'], row['local_day'], row['local_month'] = local.hour, local.day, local.month
    return row


def check(remote, expected, key, ignore=()):
    if set(remote) != set(expected) or remote[key].duplicated().any() or expected[key].duplicated().any():
        raise ValueError('Unexpected schema or duplicate IDs')
    actual = remote.set_index(key)
    wanted = expected.set_index(key)
    if not actual.index.isin(wanted.index).all():
        raise ValueError('Unexpected stored IDs')
    wanted = wanted.loc[actual.index]
    for col in wanted:
        if col in ignore:
            continue
        a, b = actual[col], wanted[col]
        if col.endswith('_utc'):
            a, b = (pd.to_datetime(v, utc=True, errors='raise') for v in (a, b))
        if pd.api.types.is_numeric_dtype(b) and not pd.api.types.is_bool_dtype(b):
            ok = np.allclose(a.to_numpy(float), b.to_numpy(float), equal_nan=True, rtol=1e-10, atol=1e-10)
        else:
            ok = (a.isna().equals(b.isna()) and a.dropna().tolist() == b.dropna().tolist())
        if not ok:
            raise ValueError(f'Conflicting stored value in {col}')
    return expected.loc[~expected[key].isin(actual.index)].copy()


def append_verified(group, rows, *, fresh=False, weather=False):
    from sync_retraining_snapshot import read_with_retry
    event = 'observed_at_utc' if weather else 'hour_utc'
    if group.online_enabled or set(group.primary_key) != {'record_id'} or group.event_time != event:
        raise ValueError('Incompatible feature group')
    if rows.empty or rows.record_id.duplicated().any() or rows.record_id.isna().any():
        raise ValueError('Empty or duplicate input')
    ignore = ('retrieved_at_utc',) if weather else ('run_id',)

    def read():
        query = group if weather else group.select_all().filter(group['record_id'] == rows.record_id.iloc[0])
        result = read_with_retry(query, group.name)
        return result.loc[result.record_id.isin(rows.record_id)] if weather else result

    missing = rows if fresh else check(read(), rows, 'record_id', ignore)
    if len(missing):
        group.insert(missing, operation='insert', wait=True)
        if len(check(read(), rows, 'record_id', ignore)):
            raise ValueError('Rows not visible after insert. Inspect ingestion before retrying.')
    return len(missing)


def upload(row):
    from hsfs.feature import Feature
    from sync_retraining_snapshot import connect
    fs = connect()
    fresh = not any(g.name == GROUP and int(g.version) == 1 for g in fs.get_feature_groups())
    if fresh:
        types = dict.fromkeys(['record_id','run_id','weather_source','air_source'], 'string')
        types.update(hour_utc='timestamp', local_hour='bigint', local_day='bigint', local_month='bigint')
        group = fs.create_feature_group(name=GROUP, version=1, primary_key=['record_id'],
            event_time='hour_utc', online_enabled=False, time_travel_format='HUDI',
            description='Karachi hourly model inputs, UTC cutoff and local calendar fields',
            statistics_config={'enabled':False},
            features=[Feature(c, type=types.get(c,'double')) for c in row])
    else:
        group = fs.get_feature_group(name=GROUP, version=1)
    return append_verified(group, row, fresh=fresh)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact-root', type=Path, required=True)
    parser.add_argument('--upload', action='store_true')
    args = parser.parse_args()
    logs = list(args.artifact_root.rglob('execution_log.json'))
    if len(logs) != 1:
        raise ValueError('Expected one execution log')
    row = build(logs[0].parent)
    receipt = dict(run_id=row.run_id.iloc[0], record_id=row.record_id.iloc[0], features=147,
                   status='offline_verified', group=GROUP)
    if args.upload:
        receipt.update(inserted=upload(row), status='remote_verified')
    print(json.dumps(receipt))
    (args.artifact_root / 'hourly_feature_receipt.json').write_text(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
