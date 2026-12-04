"""Download ERA5/CAMS reference history to a new directory; no training or upload."""

import argparse
import hashlib
import json
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

WEATHER = {
    'temperature_2m': 'temperature_c', 'relative_humidity_2m': 'humidity_pct',
    'precipitation': 'precipitation_mm', 'rain': 'rain_mm',
    'wind_speed_10m': 'wind_speed_ms', 'wind_direction_10m': 'wind_direction_deg',
}
AIR = {'us_aqi': 'us_aqi', 'pm2_5': 'pm2_5_ug_m3', 'pm10': 'pm10_ug_m3', 'uv_index': 'uv_index'}


def fetch(url, params):
    for attempt in range(3):
        try:
            response = requests.get(url, params=params, timeout=(30, 120))
            if response.status_code in {429, 500, 502, 503, 504} and attempt < 2:
                print(f'HTTP {response.status_code}; retrying in {5 * (attempt + 1)} seconds.', flush=True)
                time.sleep(5 * (attempt + 1))
                continue
            response.raise_for_status()
            result = response.json()
            if result.get('error'):
                raise ValueError(result.get('reason', 'API returned an error'))
            return result
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 2:
                raise
            print(f'Connection/read timeout; retrying in {5 * (attempt + 1)} seconds.', flush=True)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError('Requests exhausted')


def validate(data, variables, start, end):
    if data.get('utc_offset_seconds') != 0:
        raise ValueError('API response must use UTC.')
    hourly = data['hourly']
    frame = pd.DataFrame({'hour_utc': pd.to_datetime(hourly['time'], utc=True),
                          **{column: hourly[key] for key, column in variables.items()}})
    expected = pd.date_range(start, end + timedelta(days=1), inclusive='left', freq='h', tz='UTC')
    actual = pd.DatetimeIndex(frame['hour_utc']).astype(expected.dtype)
    if not actual.equals(expected):
        raise ValueError('Unexpected timestamps, duplicate hours, or missing hours.')
    for column in variables.values():
        frame[column] = pd.to_numeric(frame[column], errors='raise')
    if not np.isfinite(frame[list(variables.values())].to_numpy(dtype=float)).all():
        raise ValueError('Incomplete reference data. Nothing will be filled or replaced with forecast data. Try an earlier end date in a new output directory.')
    for column in variables.values():
        if column != 'temperature_c' and frame[column].lt(0).any():
            raise ValueError(f'Negative values: {column}')
    for column, upper in [('humidity_pct', 100), ('wind_direction_deg', 360)]:
        if column in frame and frame[column].gt(upper).any():
            raise ValueError(f'Out-of-range values: {column}')
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', required=True, type=date.fromisoformat)
    parser.add_argument('--end', required=True, type=date.fromisoformat, help='Inclusive UTC date.')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.start > args.end or args.end >= datetime.now(UTC).date():
        parser.error('Require start <= end < today in UTC.')
    if args.start < date(2026, 11, 1):
        parser.error('This retraining download must start after the frozen October test period.')
    if (args.end - args.start).days > 30:
        parser.error('Download at most 31 days per run.')
    args.output.mkdir(parents=True, exist_ok=False)
    frames = []
    metadata = {'requested_start': str(args.start), 'requested_end_inclusive': str(args.end),
                'status': 'downloading', 'sources': [], 'attribution': 'Open-Meteo; ECMWF ERA5; CAMS Global'}
    for label, url, variables, options, source, kind in [
        ('weather', 'https://archive-api.open-meteo.com/v1/archive', WEATHER,
         {'models': 'era5', 'wind_speed_unit': 'ms', 'temperature_unit': 'celsius', 'precipitation_unit': 'mm'},
         'open_meteo_era5', 'reanalysis'),
        ('air', 'https://air-quality-api.open-meteo.com/v1/air-quality', AIR,
         {'domains': 'cams_global'}, 'open_meteo_cams_global', 'modelled_estimate'),
    ]:
        params = {'latitude': 24.8607, 'longitude': 67.0011, 'start_date': str(args.start),
                  'end_date': str(args.end), 'timezone': 'UTC', 'hourly': ','.join(variables), **options}
        print(f'Downloading {label}: {args.start} through {args.end}', flush=True)
        data = fetch(url, params)
        retrieved = datetime.now(UTC).isoformat()
        (args.output / f'{label}_raw.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
        metadata['sources'].append({'endpoint': url, 'params': params, 'retrieved_at_utc': retrieved})
        (args.output / 'source_metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
        frame = validate(data, variables, args.start, args.end)
        frame[f'{label}_source'] = source
        frame[f'{label}_data_type'] = kind
        frame[f'{label}_retrieved_at_utc'] = retrieved
        frame[f'{label}_grid_latitude'] = data['latitude']
        frame[f'{label}_grid_longitude'] = data['longitude']
        frames.append(frame)
    combined = frames[0].merge(frames[1], on='hour_utc', how='outer', validate='one_to_one')
    if len(combined) != len(frames[0]) or combined.isna().any().any():
        raise ValueError('Sources do not align or metadata is missing.')
    path = args.output / 'history.csv'
    combined.to_csv(path, index=False)
    metadata.update(status='complete', rows=len(combined), history_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (args.output / 'source_metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    print(f'PASS: {len(combined)} aligned hourly rows; all ten metrics complete.')
    print(f'Saved to: {path}')
    print('ERA5 reanalysis and CAMS model estimates, not station observations.')
    print('No existing files overwritten, Hopsworks upload, training, or promotion.')


if __name__ == '__main__':
    main()
