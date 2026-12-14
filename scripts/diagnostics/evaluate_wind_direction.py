"""Compare fixed direction blends against archived ERA5 estimates, without changing forecasts."""
import argparse
import csv
import hashlib
import json
import math
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import mean
from urllib.parse import urlencode
from urllib.request import urlopen

H = timedelta(hours=1)
FILES = ('experimental-evaluation-48580073541-1.zip','experimental-evaluation-48590510387-1.zip')
METHODS = ('selected_models', 'persistence', 'previous_day')
LABELS = ('Ridge', 'Persistence', 'Previous day', 'Equal thirds', '60/20/20')


def dt(value):
    t = datetime.fromisoformat(value)
    if t.utcoffset() is None:
        raise ValueError('Missing UTC offset')
    return t.astimezone(timezone.utc)


def error(angle, reference):
    return abs((angle-reference+180) % 360 - 180)


def blend(angles, weights):
    """Average unit vectors. Use Ridge if opposing vectors cancel."""
    if len(angles) != 3 or len(weights) != 3 or min(weights) < 0 or not math.isclose(sum(weights),1):
        raise ValueError('Expected three weights summing to one')
    rad = [math.radians(a) for a in angles]
    x = sum(w*math.cos(a) for w,a in zip(weights,rad))
    y = sum(w*math.sin(a) for w,a in zip(weights,rad))
    if math.hypot(x,y) < 1e-6:
        return angles[0] % 360
    return math.degrees(math.atan2(y,x)) % 360


def bearing(speed, angle, valid=True):
    if speed is None or not math.isfinite(float(speed)) or float(speed)<=0:
        return None
    if str(valid).lower() not in ('true','1') or angle in ('',None):
        return None
    angle = float(angle)
    if not math.isfinite(angle) or not 0 <= angle <= 360:
        return None
    return angle % 360


def ingest(ref, obj):
    units = obj['hourly_units']
    if obj['utc_offset_seconds'] or units['wind_speed_10m']!='m/s' or units['wind_direction_10m']!='°':
        raise ValueError('Expected ERA5 UTC, m/s and degrees')
    data = obj['hourly']
    for stamp,speed,angle in zip(data['time'],data['wind_speed_10m'],data['wind_direction_10m'],strict=True):
        if speed is None or angle is None:
            continue
        t = datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc)
        pair = (speed,bearing(speed,angle))
        if ref.setdefault(t,pair)!=pair:
            raise ValueError('Conflicting ERA5 data '+stamp)


def references(args):
    ref = {}
    for file in FILES:
        with zipfile.ZipFile(args.backups/file) as z:
            for n in z.namelist():
                if n.endswith('/era5_response.json'):
                    ingest(ref,json.loads(z.read(n)))
    if args.fetch:
        params = dict(latitude=24.8607,longitude=67.0011,models='era5',timezone='UTC',
                      hourly='wind_speed_10m,wind_direction_10m',wind_speed_unit='ms',
                      start_date='2026-12-04',end_date='2026-12-10')
        with urlopen('https://archive-api.open-meteo.com/v1/archive?'+urlencode(params),timeout=60) as r:
            ingest(ref,json.load(r))
    return ref


def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def index(records, origin, method):
    result = {}
    for r in records:
        t = dt(r['valid_time_utc'])
        if t in result or dt(r['prediction_time_utc']) != origin:
            raise ValueError('Duplicate target or incorrect cutoff')
        if method == 'selected_models':
            if r['wind_direction_model'] != 'ridge':
                raise ValueError('Direction model changed')
        else:
            source = origin if method=='persistence' else t-24*H
            if dt(r['baseline_source_time_utc']) != source:
                raise ValueError('Incorrect baseline source')
        result[t] = bearing(r['wind_speed_ms'],r['wind_direction_deg'],r.get('wind_direction_vector_valid',True))
    if set(result) != {origin+i*H for i in range(1,25)}:
        raise ValueError('Unexpected horizons')
    return result


def rmse(values):
    return math.sqrt(mean(x*x for x in values))


def score(ref):
    chosen = {}
    for run in sorted(Path('deployment/evaluated_runs').glob('*')):
        paths = sorted(run.glob('evaluations/*/scores.csv'))
        if not paths:
            continue
        p = paths[-1]
        meta = json.loads(p.with_name('evaluation_metadata.json').read_bytes())
        o,g = dt(meta['input_cutoff_utc']),dt(meta['forecast_generated_at_utc'])
        if o not in chosen or g<chosen[o][0]:
            chosen[o] = g,p,meta
    if not chosen:
        raise SystemExit('Run from the repository root.')
    result = []
    checked = excluded = 0
    for o,(g,p,meta) in sorted(chosen.items()):
        times = [o+i*H for i in range(1,25) if o+(i-1)*H>=g]
        if len(times)!=22 or not all(t in ref for t in times):
            continue
        root = p.parents[2]
        for f in ('forecast.csv','baseline_predictions.csv'):
            data = (root/f).read_bytes().replace(b'\r\n',b'\n')
            if hashlib.sha256(data).hexdigest()!=meta['input_hashes'][f]:
                raise ValueError('Checksum mismatch '+str(root))
        raw = rows(root/'forecast.csv')
        predicted_speed = {dt(r["valid_time_utc"]):float(r["wind_speed_ms"]) for r in raw}
        base = rows(root/'baseline_predictions.csv')
        frames = [index(raw,o,METHODS[0])]
        frames.extend(index([r for r in base if r['baseline']==m],o,m) for m in METHODS[1:])
        batch = []
        for t in times:
            speed,actual = ref[t]
            angles = [frame[t] for frame in frames]
            if actual is None or None in angles:
                excluded += 1
                continue
            preds = angles+[blend(angles,[1/3]*3),blend(angles,[.6,.2,.2])]
            batch.append((o,t,speed,[error(a,actual) for a in preds],predicted_speed[t]))
        saved = {r['method']:r for r in rows(p) if r['metric']=='wind_direction_deg'}
        if batch and all(int(saved[m]['scored_hours'])==len(batch) for m in METHODS):
            for i,m in enumerate(METHODS):
                if not math.isclose(rmse([r[3][i] for r in batch]),float(saved[m]['rmse']),abs_tol=1e-6):
                    raise ValueError('Archived direction RMSE mismatch '+str(root))
            checked += 1
        result.extend(batch)
    print('Runs matching all three archived RMSEs:',checked,'Calm or invalid pairs excluded:',excluded)
    return result


def report(label,data):
    if not data:
        print(label,'no data')
        return
    print(label,len(set(r[0] for r in data)),'cutoffs,',len(data),'pairs,',len(set(r[1] for r in data)),'target hours')
    print('Degrees              RMSE      MAE')
    for i,name in enumerate(LABELS):
        values = [r[3][i] for r in data]
        print(f'{name:18} {rmse(values):6.2f}   {mean(values):6.2f}')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backups',type=Path,default=Path.cwd().parent/'AgentWeather_Backups')
    parser.add_argument('--fetch',action='store_true',help='One additional ERA5 request for Dec 4-10')
    data = score(references(parser.parse_args()))
    split = dt('2026-12-04T23:00:00+00:00')
    report('Archived ERA5 through Dec 4',[r for r in data if r[0]+24*H<=split])
    report('Reference speed below 2 m/s',[r for r in data if r[2]<2])
    report('Reference speed at least 2 m/s',[r for r in data if r[2]>=2])
    report('Later windows entirely after Dec 4 UTC',[r for r in data if r[0]+3*H>split])
    report('Forecast speed below 2 m/s',[r for r in data if r[4]<2])
    report('Forecast speed at least 2 m/s',[r for r in data if r[4]>=2])
