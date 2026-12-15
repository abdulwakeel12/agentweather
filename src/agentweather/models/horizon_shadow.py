"""Experimental direct lead 25-27 models for the Karachi experimental forecast."""
import argparse,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.preprocessing import StandardScaler

H=pd.Timedelta(hours=1)
COLS=['temperature_c','humidity_pct','us_aqi','wind_speed_ms','precipitation_mm','uv_index']
OUT=COLS+['rain_probability','wind_direction_deg']

def build(run, replay=False):
    def read(name):
        return (run/name).read_bytes()
    log=json.loads(read('execution_log.json'))
    if log['run_id']!=run.name or log['status']!='success':
        raise ValueError('Run mismatch')
    raw=read('input_history.csv')
    if hashlib.sha256(raw).hexdigest()!=log['input_history_sha256']:
        raise ValueError('History checksum mismatch')
    history=pd.read_csv(io.BytesIO(raw),low_memory=False)
    forecast=pd.read_csv(io.BytesIO(read('forecast.csv')))
    saved=json.loads(read('report_metadata.json'))['future_window']
    origin=pd.Timestamp(log['input_cutoff_utc']).tz_convert('UTC')
    issued=pd.Timestamp(log['generated_at_utc']).tz_convert('UTC')
    if not origin<=issued<=origin+3*H:raise ValueError('Unexpected issue time')
    history.index=pd.to_datetime(history.hour_utc,utc=True)
    if not (history.index==pd.date_range(end=origin,periods=len(history),freq='h')).all():
        raise ValueError('History must be hourly through cutoff')
    for key in ['weather_retrieved_at_utc','air_retrieved_at_utc']:
        retrieved=pd.to_datetime(history[key],utc=True,format='mixed')
        if retrieved.isna().any() or (retrieved>issued).any():raise ValueError('Input unavailable at issuance')
    forecast.index=pd.to_datetime(forecast.valid_time_utc,utc=True)
    if len(forecast)!=24 or not (forecast.index==pd.date_range(origin+H,periods=24,freq='h')).all():
        raise ValueError('Invalid model horizons')
    target=pd.date_range(issued.ceil('h')+H,periods=24,freq='h')
    if list(target.difference(forecast.index))!=[pd.Timestamp(r['valid_time_utc']) for r in saved['tail']]:
        raise ValueError('Saved window mismatch')

    result=[]
    baseline = saved.get("seven_day_tail", saved["tail"])
    for row, published in zip(baseline, saved["tail"], strict=True):
        end=pd.Timestamp(row['valid_time_utc'])
        lead=int((end-origin)/H)
        if "seven_day_tail" in saved:
            if published["valid_time_utc"] != row["valid_time_utc"] or published["lead"] != lead:
                raise ValueError("Published lead mismatch")
            pred = {key: published[key] for key in OUT}
            result.append(dict(lead=lead, target=end.isoformat(), training_rows=published["training_rows"],
                               wet_examples=published["wet_examples"], raw_uv=published["raw_uv"],
                               candidate=pred, seven_day={key:row[key] for key in OUT}))
            continue
        pred,count,wet=predict(history,lead)
        raw_uv=float(pred['uv_index'])
        pred['uv_index']=night_adjust(raw_uv,end)
        if not np.isfinite(pred['wind_direction_deg']) or pred['wind_speed_ms']==0:
            pred['wind_direction_deg']=None
        result.append(dict(lead=lead,target=end.isoformat(),training_rows=count,
                           wet_examples=wet,raw_uv=raw_uv,candidate=pred,
                           seven_day={key:row[key] for key in OUT}))
    now=pd.Timestamp.now(tz='UTC')
    if not replay and (now<issued or any(pd.Timestamp(r['target'])-H<now for r in result)):
        raise ValueError('Late or invalid shadow generation')
    return dict(version=1,run_id=run.name,created_at_utc=now.isoformat(),replay=replay,
                input_cutoff_utc=origin.isoformat(),issued_at_utc=issued.isoformat(),
                hashes={n:hashlib.sha256(read(n)).hexdigest() for n in
                        ('execution_log.json','input_history.csv','forecast.csv','report_metadata.json')},
                recent_gfs_wet_hours=int(((history.weather_source=='open_meteo_gfs_global')&
                                           (history.rain_mm>=.1)).sum()),rows=result)


def night_adjust(uv,end):
    # Conservative Karachi-only night window. Keep the unclipped value for audit.
    hour=end.tz_convert('Asia/Karachi').hour
    return 0.0 if hour>=21 or hour<5 else uv


def predict(history,lead):
    if lead not in (25,26,27):raise ValueError('Unexpected lead')
    v=history[COLS+['rain_mm','wind_direction_deg']].to_numpy(float)
    if not np.isfinite(v).all():raise ValueError('Invalid training data')
    angle=np.deg2rad(v[:,-1])
    wind=np.column_stack((np.sin(angle),np.cos(angle)))
    features=np.column_stack((v[:,:7],wind))
    # Training anchors use only rows at or before each anchor. Labels end at cutoff.
    i=np.r_[np.arange(168,len(v)-lead),len(v)-1]
    t=history.index[i]+lead*H
    hour=2*np.pi*t.hour/24
    year=2*np.pi*t.dayofyear/365.25
    x=np.column_stack([features[i-lag] for lag in (0,1,3,6,12,24,48,168,48-lead,72-lead)]+
                      [np.sin(hour),np.cos(hour),np.sin(2*hour),np.cos(2*hour),np.sin(year),np.cos(year)])
    y=i[:-1]+lead
    if len(y)<1000 or y[-1]!=len(v)-1:raise ValueError('Insufficient history')
    scaler=StandardScaler().fit(x[:-1])
    x=scaler.transform(x)
    def ridge(labels,mask):
        return Ridge(alpha=100).fit(x[:-1][mask],labels[mask]).predict(x[-1:])[0]
    pred=ridge(v[y,:6],np.ones(len(y),dtype=bool))
    pred[1:]=np.maximum(pred[1:],0)
    pred[1]=min(100,pred[1])
    sin,cos=ridge(wind[y],v[y,3]>0)
    direction=np.degrees(np.arctan2(sin,cos))%360 if pred[3]>0 and np.hypot(sin,cos)>1e-6 else np.nan
    wet=(v[y,6]>=.1).astype(int)
    if len(np.unique(wet))<2:raise ValueError('Need wet and dry examples')
    prob=LogisticRegression(C=.1,max_iter=1000).fit(x[:-1],wet).predict_proba(x[-1:])[0,1]
    return dict(zip(OUT,map(float,[*pred,prob,direction]))),len(y),int(wet.sum())


def main():
    import tempfile
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay',type=Path,help='Print a retrospective preview from a ZIP without saving')
    args=parser.parse_args()
    if args.replay:
        with zipfile.ZipFile(args.replay) as archive, tempfile.TemporaryDirectory() as tmp:
            log,=[n for n in archive.namelist() if n.endswith('/execution_log.json')]
            prefix=log.rsplit('/',1)[0]
            name=prefix.split('/')[-1]
            if not name.replace('_','').isalnum():
                raise ValueError('Unexpected run ID')
            run=Path(tmp)/name
            run.mkdir()
            for f in ('execution_log.json','input_history.csv','forecast.csv','report_metadata.json'):
                (run/f).write_bytes(archive.read(prefix+'/'+f))
            result=build(run,replay=True)
            print('Unscored replay only. Recent GFS wet hours:',result['recent_gfs_wet_hours'])
            for row in result['rows']:
                print('Lead',row['lead'],'raw UV',row['raw_uv'],'candidate',row['candidate'])
        return
    log,=Path('data/experimental_forecasts').glob('*/execution_log.json')
    result=build(log.parent)
    payload=json.dumps(result,indent=2,allow_nan=False)
    with (log.parent/'horizon_shadow_v1.json').open('x',encoding='utf-8') as f:
        f.write(payload)
    print('Horizon shadow saved leads:',[r['lead'] for r in result['rows']])


if __name__=='__main__':
    main()
