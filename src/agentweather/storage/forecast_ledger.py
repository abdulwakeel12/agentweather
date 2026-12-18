"""Validate saved forecasts and sync an append-only logical Hopsworks ledger.

Default: local validation only. --upload explicitly permits remote writes.
Run one ledger writer at a time. Never retry an ambiguous write automatically.
"""
import argparse
import hashlib
import io
import json
import math
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

GROUP = 'aw_forecast_ledger'
VERSION = 1
DESCRIPTION = 'AgentWeather forecast ledger v1; immutable run-method-horizon-metric records'
METRICS = {
    'us_aqi': 'US_AQI', 'temperature_c': 'degC',
    'precipitation_mm': 'mm', 'rain_probability': 'probability',
    'humidity_pct': 'percent', 'uv_index': 'index',
    'wind_speed_ms': 'm/s', 'wind_direction_deg': 'degrees',
}
STRING_COLUMNS = [
    'record_id', 'run_id', 'method', 'metric', 'unit', 'value_status',
    'origin_utc', 'target_utc', 'generated_utc', 'forecast_mode',
    'model_name', 'model_identity_json', 'source_file_sha256',
    'execution_log_sha256', 'record_sha256',
]
COLUMNS = [*STRING_COLUMNS, 'horizon_hours', 'forecast_value',
           'prospective_interval', 'generated_event_time']


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def utc(value):
    stamp = pd.Timestamp(value)
    if pd.isna(stamp) or stamp.tzinfo is None:
        raise ValueError('Missing or timezone-naive timestamp.')
    return stamp.tz_convert('UTC')


def build_ledger(run):
    run = Path(run)
    raw_log = (run / 'execution_log.json').read_bytes()
    log = json.loads(raw_log)
    run_id = log['run_id']
    if (not isinstance(run_id, str)
            or not re.fullmatch(r'\d{8}T\d{12}_[a-f0-9]{8}', run_id)
            or run.name != run_id or log.get('status') != 'success'
            or log.get('mode') != 'experimental_mixed_source'):
        raise ValueError('Expected one matching successful experimental run.')
    origin, generated = utc(log['input_cutoff_utc']), utc(log['generated_at_utc'])
    if origin != origin.floor('h') or not origin <= generated <= pd.Timestamp.now(tz='UTC'):
        raise ValueError('Invalid forecast timing.')
    if log.get('forecast_rows') != 24 or log.get('baseline_rows') != 48:
        raise ValueError('Execution row counts differ.')
    provenance = log['model_provenance']
    selected = log['selected_models']
    if not isinstance(provenance, dict) or not provenance.get('source'):
        raise ValueError('Missing model provenance.')
    plan_hash = log['evaluation_plan_sha256']
    if not re.fullmatch(r'[a-f0-9]{64}', plan_hash):
        raise ValueError('Invalid model plan checksum.')
    records = []
    extra = 0
    for filename, count, generated_column in (
        ('forecast.csv', 24, 'generated_at_utc'),
        ('baseline_predictions.csv', 48, 'forecast_generated_at_utc'),
    ):
        raw = (run / filename).read_bytes()
        frame = pd.read_csv(io.BytesIO(raw))
        if len(frame) != count or not set(METRICS).issubset(frame.columns):
            raise ValueError(f'Invalid rows/metrics: {filename}')
        methods = (['selected_models'] if count == 24 else frame['baseline'].tolist())
        if count == 24:
            frame['method'] = 'selected_models'
        else:
            if set(methods) != {'persistence', 'previous_day'}:
                raise ValueError('Unexpected baselines.')
            frame['method'] = frame['baseline']
        batches = []
        for method, part in frame.groupby('method'):
            horizons = pd.to_numeric(part['horizon_hours'], errors='raise')
            if sorted(horizons.tolist()) != list(range(1, 25)):
                raise ValueError('Duplicate, missing or invalid forecast horizons.')
            batches.append((method, part, raw))
        if count == 24 and 'display_interval_endpoints_utc' in log:
            from deployment.forecast_window import restore_window, EXTENDED
            report = (run / 'report_metadata.json').read_bytes()
            meta = json.loads(report)
            window = meta['future_window']
            if (meta['agent_run_id'] != run_id or window['method'] != log['display_extension_method']
                    or [window['start'],window['end']] != log['display_interval_endpoints_utc']):
                raise ValueError('Display metadata does not match this forecast.')
            display = restore_window(frame.sort_values('horizon_hours'), window, origin, generated)
            tail = display.loc[display.source.ne('Selected models')].copy()
            extra = len(tail)
            direct = window['method'] == EXTENDED
            if (log['display_extended_hours'] != (extra if direct else 0)
                    or log['display_extra_estimates'] != (0 if direct else extra)):
                raise ValueError('Unexpected display extension counts.')
            if extra:
                tail['horizon_hours'] = range(25, 25+extra)
                tail['prediction_time_utc'] = origin
                tail[generated_column] = generated
                tail['forecast_mode'] = log['mode']
                batches.append(('display_extension', tail, report))
        for method, part, source_bytes in batches:
            for row in part.to_dict('records'):
                h = int(row['horizon_hours'])
                target = utc(row['valid_time_utc'])
                if (utc(row['prediction_time_utc']) != origin
                        or utc(row[generated_column]) != generated
                        or target != origin + timedelta(hours=h)
                        or row['forecast_mode'] != log['mode']):
                    raise ValueError('Forecast metadata/timestamps mismatch.')
                for metric, unit in METRICS.items():
                    value = float(row[metric])
                    status = 'available'
                    if math.isnan(value) and metric == 'wind_direction_deg':
                        if method in ('selected_models', 'display_extension'):
                            flag = str(row.get('wind_direction_vector_valid', '')).lower()
                            if flag != 'false':
                                raise ValueError('Missing direction without an invalid-vector flag.')
                            status = 'unavailable_invalid_vector'
                        elif float(row['wind_speed_ms']) == 0:
                            status = 'unavailable_calm'
                        else:
                            raise ValueError('Missing baseline direction without calm wind.')
                        value = None
                    elif not math.isfinite(value):
                        raise ValueError(f'Invalid prediction: {metric}')
                    if value is not None:
                        if metric != 'temperature_c' and value < 0:
                            raise ValueError('Negative prediction.')
                        bounds = {'humidity_pct': 100, 'rain_probability': 1}
                        if metric in bounds and value > bounds[metric]:
                            raise ValueError('Prediction outside physical bounds.')
                        if metric == 'wind_direction_deg' and value >= 360:
                            raise ValueError('Wind direction must be below 360 degrees.')
                    if method == 'selected_models':
                        choice = selected[metric]
                        model = choice['model']
                        identity = {'selected_model': choice, 'provenance': provenance,
                                    'evaluation_plan_sha256': plan_hash}
                    elif method == 'display_extension':
                        model = window['method']
                        identity = {'display_method': model, 'lead': h}
                    else:
                        model = method
                        identity = {'baseline': method}
                    record = {
                        'record_id': digest(canonical([run_id, method, h, metric]).encode()),
                        'run_id': run_id, 'method': method, 'metric': metric,
                        'unit': unit, 'value_status': status,
                        'origin_utc': origin.isoformat(), 'target_utc': target.isoformat(),
                        'generated_utc': generated.isoformat(), 'forecast_mode': log['mode'],
                        'model_name': model, 'model_identity_json': canonical(identity),
                        'source_file_sha256': digest(source_bytes), 'execution_log_sha256': digest(raw_log),
                        'horizon_hours': h, 'forecast_value': value,
                        'prospective_interval': target - timedelta(hours=1) >= generated,
                    }
                    record['record_sha256'] = digest(canonical(record).encode())
                    record['generated_event_time'] = generated.floor('ms')
                    records.append(record)
    frame = pd.DataFrame(records, columns=COLUMNS)
    frame['horizon_hours'] = frame['horizon_hours'].astype('int64')
    frame['forecast_value'] = frame['forecast_value'].astype('float64')
    frame['prospective_interval'] = frame['prospective_interval'].astype(bool)
    if len(frame) != 576 + extra * len(METRICS) or frame['record_id'].duplicated().any():
        raise ValueError('Unexpected ledger count or duplicate ID.')
    return frame


def verify_rows(remote, expected, complete=True):
    """Reject changed or duplicated stored records; return missing records."""
    if set(remote.columns) != set(COLUMNS) or remote['record_id'].duplicated().any():
        raise ValueError('Ledger schema differs or contains duplicate record IDs.')
    if not set(remote['record_id']).issubset(set(expected['record_id'])):
        raise ValueError('Unexpected rows for this run.')
    actual = remote.set_index('record_id').sort_index()
    wanted = expected.set_index('record_id').loc[actual.index]
    for column in STRING_COLUMNS:
        if column != 'record_id' and actual[column].tolist() != wanted[column].tolist():
            raise ValueError(f'Existing ledger content differs: {column}. No write.')
    for column in ['horizon_hours', 'forecast_value']:
        a = pd.to_numeric(actual[column], errors='raise').to_numpy(float)
        b = wanted[column].to_numpy(float)
        if not np.allclose(a, b, rtol=1e-12, atol=1e-12, equal_nan=True):
            raise ValueError(f'Existing ledger values differ: {column}. No write.')
    flags = actual['prospective_interval'].map({True: True, False: False, 'true': True, 'false': False})
    if flags.isna().any() or flags.tolist() != wanted['prospective_interval'].tolist():
        raise ValueError('Ledger timing eligibility differs.')
    timestamps = pd.to_datetime(actual['generated_event_time'], utc=True, errors='raise')
    if timestamps.tolist() != wanted['generated_event_time'].tolist():
        raise ValueError('Ledger event timestamps differ.')
    missing = expected.loc[~expected['record_id'].isin(remote['record_id'])]
    if complete and len(missing):
        raise ValueError(f'{len(missing)} ledger records not yet visible. Inspect the materialization job.')
    return missing


def sync_ledger(fs, frame, upload=False):
    from hsfs.feature import Feature
    from sync_retraining_snapshot import read_with_retry

    available = {(g.name, int(g.version)) for g in fs.get_feature_groups()}
    fresh = (GROUP, VERSION) not in available
    if fresh:
        if not upload:
            raise ValueError('Ledger does not exist; first upload requires --upload.')
        types = {**dict.fromkeys(STRING_COLUMNS, 'string'), 'horizon_hours': 'bigint',
                 'forecast_value': 'double', 'prospective_interval': 'boolean',
                 'generated_event_time': 'timestamp'}
        group = fs.create_feature_group(
            name=GROUP, version=VERSION, description=DESCRIPTION,
            primary_key=['record_id'], event_time='generated_event_time',
            online_enabled=False, time_travel_format='HUDI',
            statistics_config={'enabled': False},
            features=[Feature(name, type=types[name]) for name in COLUMNS],
        )
        missing = frame
    else:
        group = fs.get_feature_group(name=GROUP, version=VERSION)
        if (group.description != DESCRIPTION or group.online_enabled
                or set(group.primary_key) != {'record_id'}
                or group.event_time != 'generated_event_time'):
            raise ValueError('Existing ledger configuration differs.')
        query = group.select_all().filter(group['run_id'] == frame['run_id'].iloc[0])
        remote = read_with_retry(query, GROUP)
        missing = verify_rows(remote, frame, complete=not upload)
    if upload and len(missing):
        print(f'Uploading {len(missing)} missing records; no automatic write retries.', flush=True)
        # Deterministic primary keys make identical replays upserts, not new forecasts.
        # Only absent records are sent. Conflicting content is rejected above.
        group.insert(missing, operation='upsert', wait=True)
        group = fs.get_feature_group(name=GROUP, version=VERSION)
    query = group.select_all().filter(group['run_id'] == frame['run_id'].iloc[0])
    verify_rows(read_with_retry(query, GROUP), frame)
    return {'status': 'verified', 'feature_group': GROUP, 'version': VERSION,
            'run_id': frame['run_id'].iloc[0], 'rows': len(frame),
            'verified_at_utc': datetime.now(UTC).isoformat(),
            'ledger_sha256': digest(''.join(sorted(frame['record_sha256'])).encode())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--run', type=Path)
    source.add_argument('--artifact-root', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--upload', action='store_true')
    mode.add_argument('--verify-remote', action='store_true')
    args = parser.parse_args()
    run = args.run
    if args.artifact_root:
        paths = list(args.artifact_root.rglob('execution_log.json'))
        if len(paths) != 1:
            raise ValueError('Expected exactly one forecast execution log in artifact.')
        run = paths[0].parent
    frame = build_ledger(run)
    print(f'PASS: 192 original predictions + 384 baseline predictions + {len(frame)-576} display values.')
    print('Unavailable wind directions:', int(frame['forecast_value'].isna().sum()))
    print('Run:', frame['run_id'].iloc[0])
    if not (args.upload or args.verify_remote):
        print('Local check only. No connection, upload, training or promotion.')
        return
    from sync_retraining_snapshot import connect
    lock = run / '.forecast_ledger.lock'
    with lock.open('x', encoding='utf-8') as handle:
        handle.write('Ledger sync in progress. Inspect remote jobs before retrying.\n')
    try:
        receipt = sync_ledger(connect(), frame, upload=args.upload)
        path = run / 'forecast_ledger_receipt.json'
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
        temporary.replace(path)
        print('SUCCESS: ledger read-back verified. Receipt:', path)
    finally:
        lock.unlink()


if __name__ == '__main__':
    main()
