"""Validate and optionally upload an immutable format-2 training snapshot."""

import argparse
import hashlib
import json
import os
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT = 'agentweather_wakeel12'
KEYS = ['train_X', 'train_y', 'validation_X', 'validation_y']


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_snapshot(folder):
    manifest = json.loads((folder / 'snapshot_manifest.json').read_text(encoding='utf-8'))
    identity = dict(manifest)
    snapshot = identity.pop('snapshot_sha256')
    if not re.fullmatch('[0-9a-f]{64}', snapshot) or sha(json.dumps(identity, sort_keys=True).encode()) != snapshot:
        raise ValueError('Snapshot manifest checksum mismatch.')
    if manifest['format_version'] != 2 or manifest['automatic_promotion_allowed'] is not False:
        raise ValueError('Expected a format-2 candidate-only snapshot.')
    if manifest['horizons_hours'] != list(range(1, 25)):
        raise ValueError('Unexpected forecast horizons.')
    names = {f'{key}.csv' for key in KEYS} | {
        'train_direction_mask.csv', 'validation_direction_mask.csv',
        'baseline_regression_by_horizon.csv',
    }
    if set(manifest['files']) != names:
        raise ValueError('Unexpected snapshot files.')
    frames = {}
    for name, entry in manifest['files'].items():
        path = folder / name
        raw = path.read_bytes()
        if sha(raw) != entry['sha256']:
            raise ValueError(f'File checksum mismatch: {name}')
        frame = pd.read_csv(path)
        if name != 'baseline_regression_by_horizon.csv':
            frame['hour_utc'] = pd.to_datetime(frame['hour_utc'], utc=True, errors='raise')
            frame = frame.set_index('hour_utc').sort_index()
            frame.index = frame.index.astype('datetime64[ns, UTC]')
            if not np.isfinite(frame.to_numpy(dtype=float)).all():
                raise ValueError(f'Non-finite values: {name}')
        if len(frame) != entry['rows'] or list(frame) != entry['columns'] or not frame.columns.is_unique:
            raise ValueError(f'Schema or row count mismatch: {name}')
        frames[name.removesuffix('.csv')] = frame
    start = pd.Timestamp(manifest['train_start'])
    boundary = pd.Timestamp(manifest['validation_start'])
    end = pd.Timestamp(manifest['outcome_end_exclusive'])
    if any(t.tzinfo is None or t != t.floor('h') for t in [start, boundary, end]) or not start < boundary < end:
        raise ValueError('Invalid split boundaries.')
    for split, left, right in [('train', start, boundary), ('validation', boundary, end)]:
        expected = pd.date_range(left, right - pd.Timedelta(hours=24), inclusive='left', freq='h').astype('datetime64[ns, UTC]')
        if len(expected) < 24:
            raise ValueError('Not enough usable origins.')
        for kind in ['X', 'y', 'direction_mask']:
            if not frames[f'{split}_{kind}'].index.equals(expected):
                raise ValueError(f'Unexpected timestamps: {split}_{kind}')
    for kind in ['X', 'y']:
        if list(frames[f'train_{kind}']) != list(frames[f'validation_{kind}']):
            raise ValueError('Training and validation schemas differ.')
    return manifest, {key: frames[key].astype('float64') for key in KEYS}


def connect():
    import hopsworks
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent / '.env')
    settings = {key: os.getenv(key, '').strip() for key in
                ['HOPSWORKS_HOST', 'HOPSWORKS_PROJECT', 'HOPSWORKS_API_KEY']}
    if not all(settings.values()) or settings['HOPSWORKS_PROJECT'] != PROJECT:
        raise ValueError('Missing Hopsworks settings or incorrect project.')
    project = hopsworks.login(host=settings['HOPSWORKS_HOST'], port=443,
                             project=PROJECT, api_key_value=settings['HOPSWORKS_API_KEY'], engine='python')
    if project.name != PROJECT:
        raise ValueError('Connected to unexpected project.')
    return project.get_feature_store()


def verify_table(raw, expected, name):
    if not raw.columns.is_unique or set(raw) != {'hour_utc', *expected.columns}:
        raise ValueError(f'Remote schema mismatch: {name}. No re-upload attempted.')
    stored = raw.copy()
    stored['hour_utc'] = pd.to_datetime(stored['hour_utc'], utc=True, errors='raise')
    stored = stored.set_index('hour_utc').sort_index()
    stored.index = stored.index.astype(expected.index.dtype)
    if not stored.index.equals(expected.index):
        raise ValueError(f'Remote timestamps/rows mismatch: {name}. Inspect materialization job; do not reinsert.')
    stored = stored.loc[:, expected.columns].astype('float64')
    np.testing.assert_allclose(stored.to_numpy(), expected.to_numpy(), rtol=1e-12, atol=1e-12, equal_nan=False)
    return stored


def read_with_retry(group, name):
    from hopsworks_common.client.exceptions import FeatureStoreException
    from pyarrow.flight import FlightServerError, FlightTimedOutError

    for attempt in range(1, 4):
        try:
            return group.read()
        except (FeatureStoreException, FlightServerError, FlightTimedOutError, TimeoutError) as error:
            current = error
            seen = set()
            reason = None
            while current is not None and id(current) not in seen:
                seen.add(id(current))
                if isinstance(current, (FlightTimedOutError, TimeoutError)):
                    reason = "timeout"
                    break
                if isinstance(current, FlightServerError) and any(
                    marker in str(current) for marker in (
                        "release unlocked lock",
                        "'NoneType' object has no attribute 'open'",
                    )
                ):
                    reason = "query service error"
                    break
                current = current.__cause__ or current.__context__
            if reason is None or attempt == 3:
                raise
            delay = 5 * attempt
            print(
                f"Read {reason} for {name}; retrying in {delay}s "
                f"(attempt {attempt + 1}/3). Retrying the read only.",
                flush=True,
            )
            time.sleep(delay)


def sync_tables(fs, manifest, tables, allow_create):
    from hsfs.feature import Feature

    available = {(g.name, int(g.version)): g for g in fs.get_feature_groups()}
    entries = []
    remote_tables = {}
    for key, frame in tables.items():
        name = f"aw_rt_{key.lower()}_{manifest['snapshot_sha256'][:16]}"
        group = available.get((name, 1))
        description = f"AgentWeather immutable snapshot {manifest['snapshot_sha256']}; {key}; candidate only"
        if group is None:
            if not allow_create:
                raise ValueError(f'Missing remote table: {name}. Use --upload for first upload.')
            group = fs.create_feature_group(
                name=name, version=1, description=description,
                primary_key=['hour_utc'], event_time='hour_utc', online_enabled=False,
                time_travel_format='HUDI', statistics_config={'enabled': False},
                features=[Feature('hour_utc', type='timestamp')] + [Feature(c, type='double') for c in frame],
            )
            print(f'Uploading NEW table: {name}', flush=True)
            group.insert(frame.reset_index(), wait=True)
        else:
            group = fs.get_feature_group(name=name, version=1)
            if group is None:
                raise ValueError(f'Could not retrieve existing table: {name}')
            print(f'Verifying existing table; no insert: {name}', flush=True)
        feature_names = {feature.name for feature in (group.features or [])}
        if feature_names != {'hour_utc', *frame.columns}:
            raise ValueError(f'Remote feature metadata is missing or differs: {name}')
        if group.online_enabled or group.description != description:
            raise ValueError(f'Remote table configuration/identity mismatch: {name}')
        remote_tables[key] = verify_table(read_with_retry(group, name), frame, name)
        entries.append({'key': key, 'name': name, 'version': 1, 'rows': len(frame),
                        'columns': list(frame), 'source_file_sha256': manifest['files'][f'{key}.csv']['sha256']})
        print(f'PASS: {name} timestamps, columns and values match.', flush=True)
    return remote_tables, entries


def load_remote_snapshot(folder):
    """Read dynamic-date tables and compare with the checksum-verified local snapshot."""
    manifest, local = read_snapshot(Path(folder))
    remote, groups = sync_tables(connect(), manifest, local, allow_create=False)
    return remote, {'source': 'hopsworks', 'project': PROJECT, 'snapshot_sha256': manifest['snapshot_sha256'],
                    'groups': groups, 'snapshot_manifest': manifest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--upload', action='store_true')
    mode.add_argument('--verify-remote', action='store_true')
    args = parser.parse_args()
    manifest, tables = read_snapshot(args.snapshot)
    for key, frame in tables.items():
        print(f'{key}: {len(frame)} rows, {len(frame.columns)} columns')
    print('PASS: local snapshot checksums, schemas and split timestamps.')
    if not (args.upload or args.verify_remote):
        print('Check only. No Hopsworks connection or upload.')
        return
    lock = args.snapshot / '.hopsworks_sync.lock'
    with lock.open('x', encoding='utf-8') as handle:
        handle.write('Sync in progress. If interrupted, inspect jobs before removing this lock.\n')
    try:
        _, groups = sync_tables(connect(), manifest, tables, allow_create=args.upload)
        receipt = {'format_version': 2, 'project': PROJECT, 'snapshot_sha256': manifest['snapshot_sha256'],
                   'status': 'four_tables_verified_not_promoted', 'groups': groups}
        path = args.snapshot / 'hopsworks_receipt.json'
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
        temporary.replace(path)
        print(f'SUCCESS: all four Hopsworks tables verified. Receipt: {path}')
        print('Masks and baseline files remain local. No models trained or promoted.')
    finally:
        lock.unlink()


if __name__ == '__main__':
    main()
