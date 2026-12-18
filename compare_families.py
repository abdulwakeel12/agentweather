"""Repeat a chronological model comparison from one saved hourly reference batch."""
import argparse
import hashlib
import json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from build_features import read_history
from prepare_retraining_snapshot import build_tables
from train_models import METRICS, TARGET_COLUMNS, evaluate_predictions, apply_bounds

DAY = pd.Timedelta(days=1)


def split(history):
    if history.empty or history.index.tz is None or history.index.has_duplicates:
        raise ValueError('Need unique timezone-aware hourly reference records')
    end = history.index.max() + pd.Timedelta(hours=1)
    if end != end.normalize():
        raise ValueError('Last complete UTC day must end at 23:00')
    if len(history) < 23*24:
        raise ValueError('Need at least 23 days including lookback and validation')
    for name, value in [('weather_source','open_meteo_era5'), ('air_source','open_meteo_cams_global')]:
        if not history[name].eq(value).all():
            raise ValueError('Expected ERA5 and CAMS historical references')
    first = max(history.index.min(), end-31*DAY)
    boundary = end-7*DAY
    tables, baseline, frame = build_tables(history,first+7*DAY,boundary,end)
    return tables,baseline,frame,frame.loc[frame.index<boundary],frame.loc[frame.index>=boundary]


def run(path, output, families):
    tables, baseline, frame, train, val = split(read_history(path))
    output.mkdir(parents=True,exist_ok=False)
    tx,vx = tables['train_X'],tables['validation_X']
    ty,vy = [tables[k][TARGET_COLUMNS] for k in ('train_y','validation_y')]
    evidence = dict(history_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    first=str(frame.index.min()), last=str(frame.index.max()),
                    validation_start=str(val.index.min()), training_origins=len(tx),
                    validation_origins=len(vx), families=families, deployed=False)
    print(evidence,flush=True)
    scores = [baseline.assign(model='Previous day')]
    for family in families:
        folder = output/family
        folder.mkdir()
        if family == 'Ridge':
            model = make_pipeline(StandardScaler(),Ridge(alpha=100.,solver='svd'))
            model.fit(tx,ty)
            predictions = apply_bounds(pd.DataFrame(model.predict(vx),index=vx.index,columns=TARGET_COLUMNS))
            joblib.dump(dict(pipeline=model,columns=TARGET_COLUMNS),folder/'ridge.joblib')
        elif family == 'SARIMAX':
            from train_statistical import train_metric
            parts = []
            for metric in METRICS:
                _, predicted, _, _, spec = train_metric(metric,train,val,vy,baseline)
                (folder/(metric+'.json')).write_text(json.dumps(spec,allow_nan=False))
                parts.append(predicted)
            predictions = pd.concat(parts,axis=1)
        elif family == 'LSTM':
            from src.agentweather.models.train_lstm import train_metric
            parts = []
            for metric in METRICS:
                train_metric(metric,(train,frame,ty,vy,baseline),folder)
                parts.append(read_history(folder/metric/'validation_predictions.csv'))
            predictions = pd.concat(parts,axis=1)
        else:
            raise ValueError(family)
        scores.append(evaluate_predictions(vy,predictions).assign(model=family))
        predictions.to_csv(folder/'predictions.csv',index_label='hour_utc')
    scores = pd.concat(scores,ignore_index=True)
    summary = scores.groupby(['metric','model'],as_index=False)[['rmse','mae','r2']].mean()
    scores.to_csv(output/'scores.csv',index=False)
    summary.to_csv(output/'summary.csv',index=False)
    (output/'run.json').write_text(json.dumps(evidence,indent=2))
    print(summary.to_string(index=False))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('history',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--families',nargs='+',choices=['Ridge','SARIMAX','LSTM'],default=['Ridge','SARIMAX','LSTM'])
    args=parser.parse_args()
    run(args.history,args.output,list(dict.fromkeys(args.families)))
