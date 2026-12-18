"""Score one fresh, successful daily Ridge run without changing the registry."""
import json
import os
import sys
from pathlib import Path

import pandas as pd

from forecast import read_history, read_json
from rolling_ridge import run
from src.agentweather.pipelines.run_daily_retraining import command

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / 'data/registry_cache/selected_bundle_v1_57cd718d97001c64'


def combine(training, holdout, start):
    start = pd.Timestamp(start, tz='UTC')
    expected = pd.date_range(start, periods=192, freq='h')
    if not holdout.index.astype(expected.dtype).equals(expected):
        raise ValueError('Holdout must contain exactly eight consecutive UTC days')
    before = pd.date_range(start - pd.Timedelta(days=7), periods=168, freq='h')
    if not training.index[-168:].astype(before.dtype).equals(before):
        raise ValueError('Reference lookback overlaps holdout or has a gap')
    return pd.concat([training.tail(168), holdout])


def evaluate(status_file):
    status = read_json(status_file)
    if status['status'] != 'candidate_saved' or status.get('mode') == 'recovery':
        raise ValueError('Expected a successful fresh run')
    start = status['selection_start']
    if start != status['outcome_end_exclusive']:
        raise ValueError('Holdout must begin at the training data cutoff')
    folder = status_file.parent
    receipt = folder / 'selection_status.json'
    holdout = folder / 'holdout'
    history_file = folder / 'selection_history.csv'
    output = folder / 'selection'
    try:
        command('backfill_retraining_references.py',
                ['--start', start, '--end', status['selection_end_inclusive'], '--output', holdout],
                folder / 'holdout_download.log')
        history = combine(read_history(folder / 'references/history.csv'),
                          read_history(holdout / 'history.csv'), start)
        history.to_csv(history_file, index_label='hour_utc')
        run(status_file, BUNDLE, history_file, output, eligible_only=True)
        plan = read_json(output / 'selection.json')
        result = dict(status='evaluated', winners=plan['winners'], deployed=False)
    except Exception as exc:
        receipt.write_text(json.dumps(dict(status='failed', error=type(exc).__name__, deployed=False)))
        raise
    receipt.write_text(json.dumps(result, indent=2))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as stream:
            stream.write("\nRidge winners versus current models (before activation): " +
                         (', '.join(result['winners']) or 'none') + "\n")


if __name__ == '__main__':
    status_path = Path(sys.argv[1])
    evaluate(status_path)
    if os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
            out.write(f"ridge_run={status_path.resolve().parent}\n")
