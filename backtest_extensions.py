"""Retrospective replay only. No live downloads, training artifacts or writes to the app."""
import argparse
from pathlib import Path
import pandas as pd
import numpy as np
from src.agentweather.models.horizon_shadow import predict, night_adjust, OUT
from build_features import read_history


def replay(history, start, hours):
    rows = []
    h = pd.Timedelta(hours=1)
    for origin in pd.date_range(start, periods=hours, freq='h'):
        past = history.loc[:origin]
        if not past.index.equals(pd.date_range(end=origin,periods=len(past),freq='h')):
            raise ValueError('Missing or overlapping input hours')
        for lead in (25,26):
            t = origin + lead*h
            truth = history.loc[t]
            if truth.weather_source != 'open_meteo_era5' or truth.air_source != 'open_meteo_cams_global':
                raise ValueError('Expected ERA5/CAMS reference')
            pred, _, _ = predict(past, lead)
            pred['uv_index'] = night_adjust(pred['uv_index'],t)
            # At +25/+26 the previous-day target is still in the future.
            seven = past.loc[[t - 24*k*h for k in range(2,9)]]
            base = seven.mean(numeric_only=True).to_dict()
            base['rain_probability'] = float((seven.rain_mm>=0.1).mean())
            angles = seven.wind_direction_deg[seven.wind_speed_ms>0]
            z = np.exp(1j*np.deg2rad(angles)).mean()
            base['wind_direction_deg'] = np.angle(z,deg=True)%360 if abs(z)>1e-6 else np.nan
            for key in OUT:
                y = float(truth.rain_mm>=0.1) if key=='rain_probability' else truth[key]
                if key=='wind_direction_deg' and (truth.wind_speed_ms<=0 or not np.isfinite([pred[key],base[key]]).all()):
                    continue
                if not np.isfinite([y,pred[key],base[key]]).all():
                    raise ValueError('Incomplete comparison')
                rows.append(dict(origin=origin,target=t,lead=lead,metric=key,reference=y,
                                 model=pred[key],seven_day=base[key]))
    return pd.DataFrame(rows)


def summarize(frame):
    for (lead,key),g in frame.groupby(['lead','metric']):
        for method in ['model','seven_day']:
            err=g[method]-g.reference
            if key=='wind_direction_deg':
                err=(err+180)%360-180
            mse=(err**2).mean()
            variance=g.reference.var(ddof=0)
            yield dict(lead=lead,metric=key,method=method,n=len(g),rmse=np.sqrt(mse),
                       mae=err.abs().mean(),r2=1-mse/variance if variance>0 and key!='wind_direction_deg' else None,
                       brier=mse if key=='rain_probability' else None)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('history',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--start',default='2026-09-20T00:00Z')
    p.add_argument('--hours',type=int,default=168)
    args=p.parse_args()
    x=read_history(args.history)
    start=pd.Timestamp(args.start).tz_convert('UTC')
    if args.hours<1 or start!=start.floor('h'):
        p.error('Expected a positive hour count and an exact UTC hour')
    if start+pd.Timedelta(hours=args.hours+25)>=pd.Timestamp('2026-10-01',tz='UTC'):
        p.error('Keep October test data separate')
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        df=replay(x,start,args.hours)
    args.output.mkdir(parents=True,exist_ok=False)
    df.to_csv(args.output/'comparisons.csv',index=False)
    scores=pd.DataFrame(summarize(df))
    scores.to_csv(args.output/'scores.csv',index=False)
    print(scores.pivot(index=['lead','metric'],columns='method',values='rmse'))
