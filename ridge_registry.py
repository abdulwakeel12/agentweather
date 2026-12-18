"""Versioned numeric Ridge overlays. Only a verified, committed pointer activates one."""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

POINTER = Path('config/active_ridge.json')
CACHE = Path('data/registry_cache/active_ridge.json')
NAME = 'agentweather_ridge_overlay'
ALLOWED = {'us_aqi', 'wind_speed_ms'}


def encoded(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pointer():
    return json.loads(POINTER.read_bytes()) if POINTER.exists() else None


def registry():
    import hopsworks
    project = hopsworks.login(host='eu-west.cloud.hopsworks.ai', port=443,
                              project='agentweather_wakeel12', engine='python',
                              api_key_value=os.environ['HOPSWORKS_API_KEY'])
    if project.name != 'agentweather_wakeel12':
        raise ValueError('Unexpected Hopsworks project')
    return project.get_model_registry()


def fetch(store, ref):
    model = store.get_model(NAME, version=ref['version'])
    if int(model.version) != ref['version']:
        raise ValueError('Wrong registry version')
    paths = list(Path(model.download()).rglob('ridge_overlay.json'))
    if len(paths) != 1:
        raise ValueError('Expected one overlay')
    raw = paths[0].read_bytes()
    if sha(raw) != ref['sha256']:
        raise ValueError('Registry checksum mismatch')
    return raw


def restore():
    ref = pointer()
    if ref:
        raw = fetch(registry(), ref)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_bytes(raw)


def active():
    ref = pointer()
    if not ref:
        return {}
    raw = CACHE.read_bytes()
    if sha(raw) != ref['sha256']:
        raise ValueError('Active Ridge version is unavailable or changed')
    models = json.loads(raw)['models']
    if not models or not set(models) <= ALLOWED:
        raise ValueError('Invalid model set')
    return models


def export(model, metric):
    pipe = model['pipelines_by_alpha'][model['selected_alpha_by_metric'][metric]]
    scale, ridge = pipe.named_steps['scaler'], pipe.named_steps['ridge']
    ix = [model['target_columns'].index(f'{metric}_t_plus_{h}h') for h in range(1,25)]
    return dict(columns=model['feature_columns'], mean=scale.mean_.tolist(),
                scale=scale.scale_.tolist(), coef=ridge.coef_[ix].tolist(),
                intercept=ridge.intercept_[ix].tolist())


def predict(params, features):
    import numpy as np
    if list(features) != params['columns']:
        raise ValueError('Ridge feature mismatch')
    z = (features.to_numpy(float) - params['mean']) / params['scale']
    values = z @ np.asarray(params['coef']).T + params['intercept']
    if values.shape != (len(features), 24) or not np.isfinite(values).all():
        raise ValueError('Invalid Ridge values')
    return np.maximum(values, 0)


def overlay(frame, features, models):
    if models and frame.horizon_hours.tolist() != list(range(1,25)):
        raise ValueError('Unexpected forecast order')
    for metric, params in models.items():
        frame[metric] = predict(params, features)[0]
        frame[metric + '_model'] = 'ridge'
    return frame


def publish(store, previous, models, evidence):
    if not models or not set(models) <= ALLOWED or pointer() != previous:
        raise ValueError('Invalid or stale selection')
    raw = encoded(dict(models=models, evidence=evidence, previous=previous))
    with tempfile.TemporaryDirectory() as temp:
        (Path(temp) / 'ridge_overlay.json').write_bytes(raw)
        model = store.python.create_model(name=NAME, description='Validated Karachi Ridge coefficients')
        model.save(temp)
    ref = dict(version=int(model.version), sha256=sha(raw))
    fetch(store, ref)
    if pointer() != previous:
        raise ValueError('Concurrent change to active model')
    POINTER.parent.mkdir(parents=True, exist_ok=True)
    tmp = POINTER.with_suffix('.tmp')
    tmp.write_bytes(encoded(ref) + b'\n')
    tmp.replace(POINTER)
    return ref


def promote(folder):
    import joblib
    import numpy as np
    import pandas as pd
    from build_features import make_features
    from forecast import read_history
    from compare_snapshot_models import ridge_predictions
    from rolling_ridge import choose
    plan = json.loads((folder / 'selection/selection.json').read_bytes())
    previous = pointer()
    if plan['incumbent'] != previous:
        raise ValueError('Selection used a different incumbent')
    decisions = choose(pd.read_csv(folder / 'selection/scores.csv', float_precision='round_trip'))
    winners = [d['metric'] for d in decisions if d['eligible_for_review']]
    if winners != plan['winners']:
        raise ValueError('Inconsistent selection')
    if not winners:
        print('No qualifying replacement. Keeping current registry selection.')
        return
    path = Path(plan['candidate'])
    history = folder / 'selection_history.csv'
    if sha(path.read_bytes()) != plan['sha256'] or sha(history.read_bytes()) != plan['history_sha256']:
        raise ValueError('Selection inputs changed')
    model = joblib.load(path)
    x = make_features(read_history(history)).loc[plan['start']:plan['end']]
    if len(x) != 168:
        raise ValueError('Incomplete parity test')
    expected = ridge_predictions(model, x)
    models = active()
    for metric in winners:
        params = export(model, metric)
        cols = [f'{metric}_t_plus_{h}h' for h in range(1,25)]
        np.testing.assert_allclose(predict(params, x), expected[cols].to_numpy(), rtol=1e-8, atol=1e-8)
        models[metric] = params
    evidence = {k: plan[k] for k in ['sha256','history_sha256','start','end','decisions','winners']}
    ref = publish(registry(), previous, models, evidence)
    print('Verified registry version pending Git activation:', ref['version'], winners)


if __name__ == '__main__':
    if sys.argv[1:] == ['restore']:
        restore()
    elif len(sys.argv) == 3 and sys.argv[1] == 'promote':
        promote(Path(sys.argv[2]))
    else:
        raise SystemExit('Expected restore or promote RUN_FOLDER')
