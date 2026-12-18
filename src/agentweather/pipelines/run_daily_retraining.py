"""Prepare and train a dated Ridge candidate; never promote or publish forecasts."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from src.agentweather.data.paths import PROJECT_ROOT as ROOT


def window(as_of):
    # This is a buffer, not a guarantee that references have been published.
    last_day = as_of - timedelta(days=7)
    start = max(date(2026, 11, 1), last_day - timedelta(days=30))
    end = last_day + timedelta(days=1)
    train = start + timedelta(days=7)
    validation = end - timedelta(days=7)
    if (validation - train).days < 8:
        raise ValueError('Not enough post-October reference history for this rolling window.')
    return dict(reference_start=str(start), reference_end_inclusive=str(last_day),
                train_start=str(train), validation_start=str(validation),
                outcome_end_exclusive=str(end))


def export_schema(source, output):
    manifest = json.loads(source.read_text(encoding='utf-8-sig'))
    groups = []
    for split in ['train', 'validation']:
        for kind, count in [('X', 147), ('y', 216)]:
            matches = [g for g in manifest['groups'] if g['split'] == split and g['kind'] == kind]
            if len(matches) != 1:
                raise ValueError(f'Missing or duplicate schema: {split}/{kind}')
            columns = matches[0]['columns']
            if len(columns) != count or len(set(columns)) != count or not all(isinstance(c, str) for c in columns):
                raise ValueError(f'Unexpected schema: {split}/{kind}')
            groups.append(dict(split=split, kind=kind, columns=columns))
    for kind in ['X', 'y']:
        if groups[['X', 'y'].index(kind)]['columns'] != groups[2 + ['X', 'y'].index(kind)]['columns']:
            raise ValueError('Training and validation schemas differ.')
    payload = dict(purpose='Column compatibility only; no rows or credentials', groups=groups)
    content = json.dumps(payload, indent=2) + '\n'
    if output.exists():
        if json.loads(output.read_text()) != payload:
            raise FileExistsError('Different schema already exists; refusing to replace it.')
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(content, encoding='utf-8')
    print(f'Schema ready: {output}')


def command(script, arguments, log):
    with log.open('w', encoding='utf-8') as stream:
        process = subprocess.Popen([sys.executable, '-u', str(ROOT / script), *map(str, arguments)],
                                   cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding='utf-8', errors='replace')
        for line in process.stdout:
            print(line, end='', flush=True)
            stream.write(line)
        code = process.wait()
    if code:
        raise subprocess.CalledProcessError(code, script)


def run(args):
    resume_root = getattr(args, 'resume_root', None)
    saved_snapshot = None
    if resume_root is not None:
        from sync_retraining_snapshot import read_snapshot
        matches = list(resume_root.rglob('snapshot_manifest.json'))
        if len(matches) != 1:
            raise ValueError('Recovery artifact must contain exactly one snapshot_manifest.json.')
        saved_snapshot = matches[0].parent
        manifest, tables = read_snapshot(saved_snapshot)
        schema_groups = json.loads(args.schema.read_text(encoding='utf-8-sig'))['groups']
        for group in schema_groups:
            if list(tables[f"{group['split']}_{group['kind']}"]) != group['columns']:
                raise ValueError('Recovery columns differ from the committed schema.')
        start = datetime.fromisoformat(manifest['train_start']).date() - timedelta(days=7)
        end = datetime.fromisoformat(manifest['outcome_end_exclusive']).date()
        dates = dict(reference_start=str(start), reference_end_inclusive=str(end - timedelta(days=1)),
                     train_start=manifest['train_start'], validation_start=manifest['validation_start'],
                     outcome_end_exclusive=manifest['outcome_end_exclusive'])
    else:
        dates = window(datetime.now(UTC).date())
    if args.select and saved_snapshot is not None:
        raise ValueError('Recovery verifies the original snapshot only. Use a fresh run for selection.')
    if args.select:
        # Reserve seven days of origins plus the final 24 hours of outcomes.
        dates = window(datetime.now(UTC).date() - timedelta(days=8))
        dates['selection_start'] = dates['outcome_end_exclusive']
        dates['selection_end_inclusive'] = str(date.fromisoformat(dates['selection_start']) + timedelta(days=7))
    if args.plan:
        print(json.dumps(dict(**dates, reference_delay_days=7, automatic_promotion_allowed=False), indent=2))
        print('Plan only. No network requests, upload, training, or file changes.')
        return
    schema = args.schema.resolve()
    if not schema.is_file():
        raise FileNotFoundError(f'Export the column schema first: {schema}')
    run_id = datetime.now(UTC).strftime('%Y%m%dT%H%M%S%f')
    output = ROOT / 'data/daily_retraining' / run_id
    output.mkdir(parents=True, exist_ok=False)
    status = dict(status='running', **dates, automatic_promotion_allowed=False,
                  run_id=run_id, git_commit=os.getenv('GITHUB_SHA'),
                  schema_sha256=hashlib.sha256(schema.read_bytes()).hexdigest(),
                  stage='download', candidate=None)
    reference = output / 'references'
    snapshot = output / 'snapshot'
    models = ROOT / 'data/models'
    before = set(models.glob('ridge_tuned_*'))
    exit_code = 0
    try:
        if saved_snapshot is not None:
            status.update(stage='verify_recovered_snapshot', mode='recovery',
                          recovered_snapshot_sha256=manifest['snapshot_sha256'],
                          recovery_run_id=os.getenv('RECOVERY_RUN_ID'))
            snapshot.mkdir()
            # Copy only validated snapshot tables and manifest, never saved model binaries.
            for filename in [*manifest['files'], 'snapshot_manifest.json']:
                shutil.copy2(saved_snapshot / filename, snapshot / filename)
            print('Recovery: skipping reference download and all inserts.', flush=True)
            command('sync_retraining_snapshot.py', ['--snapshot', snapshot, '--verify-remote'], output / 'sync.log')
        else:
            command('backfill_retraining_references.py', ['--start', dates['reference_start'], '--end',
                    dates['reference_end_inclusive'], '--output', reference], output / 'download.log')
            status['stage'] = 'prepare'
            command('prepare_retraining_snapshot.py', ['--history', reference / 'history.csv',
                    '--train-start', dates['train_start'], '--validation-start', dates['validation_start'],
                    '--end', dates['outcome_end_exclusive'], '--source-kind', 'historical_reference',
                    '--schema-manifest', schema, '--output', snapshot], output / 'prepare.log')
            status['stage'] = 'upload_and_verify'
            command('sync_retraining_snapshot.py', ['--snapshot', snapshot, '--upload'], output / 'sync.log')
        status['stage'] = 'train_from_hopsworks'
        command('train_snapshot_ridge.py', ['--snapshot', snapshot], output / 'train.log')
        created = set(models.glob('ridge_tuned_*')) - before
        if len(created) != 1:
            raise ValueError('Expected exactly one new candidate directory.')
        candidate = created.pop()
        required = ['candidate.joblib', 'selection_summary.csv', 'selected_comparison.csv']
        for name in required:
            if not (candidate / name).is_file():
                raise ValueError(f'Candidate output missing: {name}')
        status.update(status='candidate_saved', stage='complete', candidate=str(candidate.relative_to(ROOT)),
                      candidate_sha256=hashlib.sha256((candidate / 'candidate.joblib').read_bytes()).hexdigest())
    except subprocess.CalledProcessError as exc:
        download_log = output / 'download.log'
        # Only the known incomplete-data validation result is a non-fatal pending state.
        if status['stage'] == 'download' and download_log.is_file() and 'ValueError: Incomplete reference data.' in download_log.read_text():
            status.update(status='pending_data', reason='Reference values incomplete; no upload or training attempted.')
        else:
            status.update(status='failed', reason=str(exc))
            exit_code = 1
    except Exception as exc:
        status.update(status='failed', reason=str(exc))
        exit_code = 1
    finally:
        status['finished_at_utc'] = datetime.now(UTC).isoformat()
        (output / 'run_status.json').write_text(json.dumps(status, indent=2) + '\n', encoding='utf-8')
        print(f"\nDaily training status: {status['status']}; report: {output / 'run_status.json'}")
        summary = os.getenv('GITHUB_STEP_SUMMARY')
        if summary:
            with open(summary, 'a', encoding='utf-8') as stream:
                stream.write(f"## Daily candidate training: {status['status']}\n\n")
                stream.write(f"Reference dates: {dates['reference_start']} to {dates['reference_end_inclusive']} UTC.\n\n")
                stream.write('No model promotion or dashboard publication. Validation scores tune the candidate; they do not approve deployment.\n')
                if status.get('reason'):
                    stream.write(f"\n{status['reason']}\n")
    if args.select and status['status'] == 'candidate_saved':
        command('daily_selection.py', [output / 'run_status.json'], output / 'selection.log')
    if exit_code:
        raise SystemExit(exit_code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--export-schema', type=Path, help='Original verified Hopsworks snapshot manifest.')
    mode.add_argument('--resume-root', type=Path, help='Extracted artifact containing one saved snapshot; verify only, never insert.')
    mode.add_argument('--plan', action='store_true', help='Print rolling dates without performing work.')
    parser.add_argument('--select', action='store_true', help='Reserve eight days and evaluate Ridge against bundle v1.')
    parser.add_argument('--schema', type=Path, default=ROOT / 'config/retraining_schema.json')
    args = parser.parse_args()
    if args.export_schema:
        export_schema(args.export_schema, args.schema)
    else:
        run(args)


if __name__ == '__main__':
    main()
