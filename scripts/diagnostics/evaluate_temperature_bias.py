"""Retrospective, frozen-offset temperature audit. Read-only. Use --fetch for one ERA5 query."""
import argparse, csv, hashlib, json, math, zipfile
from pathlib import Path
from datetime import datetime, timezone, timedelta
from statistics import mean
from collections import defaultdict
from urllib.parse import urlencode
from urllib.request import urlopen
from src.agentweather.models.temperature_bias import adjust_temperature, adjust_morning

H = timedelta(hours=1)
UTC = timezone.utc
def dt(s):
    t = datetime.fromisoformat(s)
    if t.tzinfo is None:
        raise ValueError('UTC offset missing')
    return t.astimezone(UTC)

START = dt('2026-12-01T00:00:00+00:00')
LAST = dt('2026-12-04T14:00:00+00:00')
END = dt('2026-12-10T00:00:00+00:00')
FILES = ('experimental-evaluation-48580073541-1.zip','experimental-evaluation-48590510387-1.zip')

def ingest(ref, obj):
    if obj['utc_offset_seconds'] or obj['hourly_units']['temperature_2m']!='°C':
        raise ValueError('Expected ERA5 UTC / Celsius')
    data = obj['hourly']
    for stamp, value in zip(data['time'],data['temperature_2m'],strict=True):
        if value is None: continue
        t = datetime.fromisoformat(stamp).replace(tzinfo=UTC)
        if not math.isfinite(value) or ref.setdefault(t,value)!=value:
            raise ValueError('Invalid or conflicting ERA5 reference '+stamp)

def refs(args):
    ref={}
    for file in FILES:
        with zipfile.ZipFile(args.backups/file) as z:
            for n in z.namelist():
                if n.endswith('/era5_response.json'):
                    ingest(ref,json.loads(z.read(n)))
    if args.fetch:
        params=dict(latitude=24.8607,longitude=67.0011,models='era5',timezone='UTC',
                    hourly='temperature_2m',temperature_unit='celsius',
                    start_date='2026-12-04',end_date='2026-12-10')
        with urlopen('https://archive-api.open-meteo.com/v1/archive?'+urlencode(params),timeout=60) as r:
            ingest(ref,json.load(r))
    return ref

def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def score(ref, forward=False):
    chosen={}
    for run in sorted(Path('deployment/evaluated_runs').glob('*')):
        scores=sorted(run.glob('evaluations/*/scores.csv'))
        if not scores: continue
        path=scores[-1]
        m=json.loads(path.with_name('evaluation_metadata.json').read_bytes())
        o,g=dt(m['input_cutoff_utc']),dt(m['forecast_generated_at_utc'])
        eligible = START <= o <= END-24*H
        if forward:
            eligible = dt('2026-12-16T00:00:00+00:00') <= o < dt('2026-12-30T00:00:00+00:00')
        if eligible and (o not in chosen or g<chosen[o][0]):
            chosen[o]=(g,path,m)
    if forward:
        # One optional request, only for cutoffs with complete archived temperature scores.
        chosen = {o:item for o,item in chosen.items() if
                  {r['method'] for r in rows(item[1]) if r['metric']=='temperature_c'
                   and int(r['scored_hours'])==22} >= {'selected_models','previous_day'}}
        if not chosen:
            return []
        params=dict(latitude=24.8607, longitude=67.0011, models='era5', timezone='UTC',
                    hourly='temperature_2m', temperature_unit='celsius',
                    start_date=str(min(chosen).date()), end_date=str((max(chosen)+24*H).date()))
        with urlopen('https://archive-api.open-meteo.com/v1/archive?'+urlencode(params),timeout=60) as r:
            ingest(ref,json.load(r))
    if not chosen: raise SystemExit('Run from the project root with evaluated runs available.')
    result=[]
    verified=0
    partial=0
    for o,(g,p,m) in sorted(chosen.items()):
        root=p.parents[2]
        for f in ['forecast.csv','baseline_predictions.csv']:
            data=(root/f).read_bytes().replace(b'\r\n',b'\n')
            if hashlib.sha256(data).hexdigest()!=m['input_hashes'][f]:
                raise ValueError('Checksum mismatch '+str(root))
        raw=rows(root/'forecast.csv')
        base=[r for r in rows(root/'baseline_predictions.csv') if r['baseline']=='previous_day']
        if any(r['temperature_c_model']!='sarimax' for r in raw):
            raise ValueError('Model changed')
        if any(dt(r['baseline_source_time_utc'])!=dt(r['valid_time_utc'])-24*H for r in base):
            raise ValueError('Incorrect baseline time')
        a,b=[{dt(r['valid_time_utc']):float(r['temperature_c']) for r in data} for data in [raw,base]]
        if len(raw)!=24 or len(base)!=24 or not a.keys()==b.keys()=={o+i*H for i in range(1,25)}:
            raise ValueError('Missing forecast hours')
        times=[t for t in sorted(a) if t-H>=g]
        if len(times)!=22 or not all(t in ref for t in times): continue
        runrows=[]
        for t in times:
            x,y=a[t]-ref[t],b[t]-ref[t]
            if not math.isfinite(x+y): raise ValueError('Invalid forecast')
            runrows.append((o,t,x,y,adjust_temperature(a[t],t,model='sarimax')-ref[t],
                            adjust_morning(a[t],t,model='sarimax')-ref[t]))
        checked=0
        has_partial=False
        for r in rows(p):
            if r['metric']=='temperature_c' and r['method']=='selected_models':
                has_partial = 0 < int(r['scored_hours']) < 22
            if r['metric']=='temperature_c' and r['method'] in ('selected_models','previous_day') and int(r['scored_hours'])==22:
                j=2 if r['method']=='selected_models' else 3
                if abs(rmse([v[j] for v in runrows])-float(r['rmse']))>1e-6:
                    raise ValueError('ERA5 mismatch with archived scores '+str(root))
                checked+=1
        verified+=checked==2
        partial+=has_partial
        result.extend(runrows)
    print('Matched both archived RMSEs for',verified,'complete runs out of',len(result)//22)
    print("Partial archived scores:",partial,"Remaining without full verification:",len(result)//22-verified-partial)
    return result

def rmse(x):
    return math.sqrt(mean(v*v for v in x))

def report(label,data):
    print(label)
    if not data:
        print('No full runs available');return
    groups=defaultdict(list)
    for r in data: groups[r[1]].append(r)
    print(len(data)//22,'runs,',len(data),'pairs,',len(groups),'distinct target hours')
    print('RMSE C                   SARIMAX   Previous   Adjusted    Morning')
    print('Per forecast-hour     ',*(f'{rmse([v[i] for v in data]):10.4f}' for i in (2,3,4,5)))
    print('Equal target weights  ',*(f'{math.sqrt(mean(mean(r[i]**2 for r in group) for group in groups.values())):10.4f}' for i in (2,3,4,5)))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--backups',type=Path,default=Path.cwd().parent/'AgentWeather_Backups')
    p.add_argument('--fetch',action='store_true',help='Query Open-Meteo once for Dec 4-10 ERA5 temperatures')
    p.add_argument('--forward',action='store_true',help='Check Dec 16-29 UTC cutoffs with complete scores. At most one ERA5 request.')
    args=p.parse_args()
    if args.forward:
        if args.fetch:
            p.error('Choose either --forward or --fetch')
        report('Forward check, Dec 16-29 2026 UTC cutoffs', score({},forward=True))
        raise SystemExit(0)
    print('Retrospective ERA5 comparison. References became available after forecast generation.')
    data=score(refs(args))
    report('Expanded Dec 1 onward, including original sample',data)
    later=[r for r in data if r[0]+3*H>LAST]
    report('Only runs with all targets after Dec 4 14:00 UTC',later)
    if later:
        print('Later paired RMSE by Karachi target time, C')
        print('Hours  Pairs    SARIMAX   Previous   Adjusted    Morning')
        for i in range(4):
            part=[r for r in later if ((r[1].hour+5)%24)//6==i]
            if part:
                print(f'{6*i:02}-{6*i+5:02} {len(part):6}',*(f'{rmse([r[j] for r in part]):10.4f}' for j in (2,3,4,5)))
