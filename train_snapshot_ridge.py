"""Train a Ridge integration candidate from a verified dated Hopsworks snapshot."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

import train_models as trainer
from sync_retraining_snapshot import load_remote_snapshot


def prepare_training(folder):
    tables, provenance = load_remote_snapshot(folder)
    manifest = provenance['snapshot_manifest']
    baseline_path = folder / 'baseline_regression_by_horizon.csv'
    raw = baseline_path.read_bytes()
    expected_hash = manifest['files'][baseline_path.name]['sha256']
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise ValueError('Snapshot baseline changed after validation.')
    baseline = pd.read_csv(baseline_path)
    trainer.validate_score_table(baseline, 'rmse')
    for column in ['mae', 'rmse']:
        scores = baseline[column].to_numpy(dtype=float)
        if not np.isfinite(scores).all() or (scores < 0).any():
            raise ValueError(f'Invalid baseline {column}.')
    x_train = tables['train_X']
    y_train = tables['train_y'].loc[:, trainer.TARGET_COLUMNS]
    x_val = tables['validation_X']
    y_val = tables['validation_y'].loc[:, trainer.TARGET_COLUMNS]
    if list(x_train) != list(x_val):
        raise ValueError('Training and validation feature schemas differ.')
    if not x_train.index.equals(y_train.index) or not x_val.index.equals(y_val.index):
        raise ValueError('Features and targets are not aligned.')
    if x_train.index.max() + pd.Timedelta(hours=24) >= x_val.index.min():
        raise ValueError('Training labels overlap validation origins.')
    provenance.update({
        'baseline_source': 'snapshot_previous_day_baseline',
        'baseline_sha256': expected_hash,
        'automatic_promotion_allowed': False,
        'purpose': 'dated_snapshot_training_integration',
    })
    print(f'Training rows: {len(x_train)}; validation rows: {len(x_val)}')
    print(f'Features: {len(x_train.columns)}; Ridge targets: {len(y_train.columns)}')
    print('Training source: Hopsworks; baseline source: matching snapshot.')
    return (x_train, y_train, x_val, y_val), baseline, provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', required=True, type=Path)
    parser.add_argument('--check-data-only', action='store_true')
    args = parser.parse_args()
    data, baseline, provenance = prepare_training(args.snapshot.resolve())
    if args.check_data_only:
        print('PASS: dated training data and matching baseline loaded. No training performed.')
        return
    trainer.train_ridge(training_data=data, baseline=baseline, provenance=provenance)
    print('Candidate only: no registry upload, promotion, or dashboard change.')
    print('Validation selects Ridge alpha; these scores are not an independent promotion test.')


if __name__ == '__main__':
    main()
