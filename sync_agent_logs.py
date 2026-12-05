"""Upload version-2 LLM audit events and failures from a saved forecast artifact.

Default is local validation only. No LLM calls or forecast changes are made.
"""
import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

GROUPS = {'calls': 'aw_agent_call_log', 'failures': 'aw_agent_failure_log'}
STRINGS = ['event_id', 'run_id', 'call_id', 'agent', 'event', 'status',
           'event_json', 'event_sha256']
COLUMNS = [*STRINGS, 'event_time']
DESCRIPTION = 'AgentWeather v2 LLM audit events; immutable call-event IDs; redacted payloads'


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def sha(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def stamp(value):
    value = pd.Timestamp(value)
    if pd.isna(value) or value.tzinfo is None:
        raise ValueError('Missing or timezone-naive audit timestamp.')
    return value.tz_convert('UTC')


def load_events(folder):
    folder = Path(folder)
    if not re.fullmatch(r'\d{8}T\d{12}_[a-f0-9]{8}', folder.name):
        raise ValueError('Expected a dated forecast run directory.')
    path = folder / 'llm_calls.jsonl'
    if not path.exists():
        return {}, 'no_llm_events'
    raw_events = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if not raw_events:
        return {}, 'no_llm_events'
    if any(not isinstance(e, dict) for e in raw_events):
        raise ValueError('Audit events must be objects.')
    if all(e.get('log_schema_version') is None for e in raw_events):
        return {}, 'legacy_metadata_only'
    records = []
    seen = set()
    calls = {}
    failure_ids = set()
    for e in raw_events:
        if (e.get('log_schema_version') != 2 or e.get('run_id') != folder.name
                or not re.fullmatch(r'[a-f0-9]{32}', e.get('call_id', ''))):
            raise ValueError('Mixed schemas or mismatched audit identity.')
        call = e['call_id']; event = e.get('event'); status = e.get('status')
        if (event, status) not in {('request_started', 'started'), ('completed', 'success'),
                                   ('completed', 'failed'), ('skipped', 'skipped')}:
            raise ValueError('Invalid audit lifecycle status.')
        if (call, event) in seen:
            raise ValueError('Duplicate audit event.')
        seen.add((call, event))
        when = stamp(e['timestamp_utc'])
        if when > pd.Timestamp.now(tz='UTC'):
            raise ValueError('Audit event is in the future.')
        payload = e.get('request_payload')
        if (not isinstance(payload, dict) or set(payload) != {
                'model', 'temperature', 'max_completion_tokens', 'response_format', 'messages'}):
            raise ValueError('Unexpected request payload fields.')
        messages = payload['messages']
        if (not isinstance(messages, list) or len(messages) != 2
                or [m.get('role') for m in messages] != ['system','user']
                or any(set(m) != {'role','content'} or not isinstance(m['content'], str) for m in messages)):
            raise ValueError('Expected recorded system and user prompts.')
        if e.get('response_body') is not None and not isinstance(e['response_body'], str):
            raise ValueError('Invalid recorded response body.')
        if e.get('response_capture') not in {'no_response_received','http_body','parsed_json'}:
            raise ValueError('Unknown response capture mode.')
        if type(e.get('response_truncated')) is not bool:
            raise ValueError('Missing response truncation indicator.')
        if event != 'request_started':
            if type(e.get('latency_ms')) is not int or e['latency_ms'] < 0:
                raise ValueError('Invalid terminal latency.')
        if event == 'request_started':
            if call in calls:
                raise ValueError('Call was already started or skipped.')
            calls[call] = (e, when, False)
        elif event == 'skipped':
            if call in calls or e.get('request_sent') is not False:
                raise ValueError('Invalid skipped-call state.')
            calls[call] = (e, when, True)
        else:
            if call not in calls or calls[call][2]:
                raise ValueError('Completion without an unmatched start.')
            start, started_at, _ = calls[call]
            for field in ('agent','provider','model','prompt_version','input_sha256','request_payload'):
                if e.get(field) != start.get(field):
                    raise ValueError('Call metadata changed between start and completion.')
            if when < started_at or e.get('request_sent') is not True:
                raise ValueError('Invalid completion timing/state.')
            calls[call] = (start, started_at, True)
        if status == 'success' and (e.get('method') != 'groq_sentence_ordering'
                                   or e.get('http_status') != 200 or e.get('fallback_reason') is not None):
            raise ValueError('Inconsistent successful call.')
        if status == 'failed' and not e.get('fallback_reason'):
            raise ValueError('Failed call without reason.')
        event_id = sha(canonical([folder.name, call, event]))
        if status == 'failed' or e.get('fallback_reason') == 'missing_api_key':
            failure_ids.add(event_id)
        encoded = canonical(e)
        records.append({
            'event_id': event_id, 'run_id': folder.name, 'call_id': call,
            'agent': e['agent'], 'event': event, 'status': status,
            'event_json': encoded, 'event_sha256': sha(encoded),
            'event_time': when.floor('ms'),
        })
    frame = pd.DataFrame(records, columns=COLUMNS)
    failures = frame.loc[frame.event_id.isin(failure_ids)].copy()
    incomplete = sum(not terminal for _, _, terminal in calls.values())
    print(f'Calls: {len(calls)}; events: {len(frame)}; failures/configuration errors: {len(failures)}; unfinished: {incomplete}')
    # Unmatched starts are retained as starts, never fabricated completions/failures.
    return {'calls': frame, 'failures': failures}, 'validated'


def verify(remote, expected, complete):
    if set(remote.columns) != set(COLUMNS) or remote.event_id.duplicated().any():
        raise ValueError('Remote audit schema or event IDs differ.')
    if not set(remote.event_id).issubset(set(expected.event_id)):
        raise ValueError('Unexpected remote events for this run.')
    a = remote.set_index('event_id').sort_index()
    b = expected.set_index('event_id').loc[a.index]
    for name in STRINGS:
        if name != 'event_id' and a[name].tolist() != b[name].tolist():
            raise ValueError(f'Remote audit content differs: {name}. No write.')
    if pd.to_datetime(a.event_time, utc=True).tolist() != b.event_time.tolist():
        raise ValueError('Remote audit timestamps differ.')
    missing = expected.loc[~expected.event_id.isin(remote.event_id)]
    if complete and len(missing):
        raise ValueError('Audit rows not fully visible; inspect materialization job before retrying.')
    return missing


def sync(fs, frames, run_id, upload=False):
    from hsfs.feature import Feature
    from sync_retraining_snapshot import read_with_retry

    available = {(g.name, int(g.version)) for g in fs.get_feature_groups()}
    receipts = []
    for kind, frame in frames.items():
        name = GROUPS[kind]
        exists = (name, 1) in available
        if not exists and frame.empty:
            receipts.append({'name': name, 'rows': 0, 'status': 'no_events_no_group_needed'})
            continue
        if not exists:
            if not upload:
                raise ValueError(f'Missing {name}; first upload requires --upload.')
            group = fs.create_feature_group(
                name=name, version=1, description=DESCRIPTION,
                primary_key=['event_id'], event_time='event_time', online_enabled=False,
                time_travel_format='HUDI', statistics_config={'enabled': False},
                features=[Feature(c, type='string') for c in STRINGS]
                         + [Feature('event_time', type='timestamp')],
            )
            missing = frame
        else:
            group = fs.get_feature_group(name=name, version=1)
            if (group.description != DESCRIPTION or group.online_enabled
                    or set(group.primary_key) != {'event_id'} or group.event_time != 'event_time'):
                raise ValueError('Audit group configuration differs.')
            query = group.select_all().filter(group['run_id'] == run_id)
            missing = verify(read_with_retry(query, name), frame, complete=not upload)
        if upload and len(missing):
            print(f'Uploading {len(missing)} events to {name}; no automatic write retry.', flush=True)
            group.insert(missing, operation='upsert', wait=True)
            group = fs.get_feature_group(name=name, version=1)
        query = group.select_all().filter(group['run_id'] == run_id)
        verify(read_with_retry(query, name), frame, complete=True)
        receipts.append({'name': name, 'version': 1, 'rows': len(frame), 'status': 'verified',
                         'events_sha256': sha(''.join(sorted(frame.event_sha256)))})
    return receipts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--run', type=Path)
    source.add_argument('--artifact-root', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--upload', action='store_true')
    mode.add_argument('--verify-remote', action='store_true')
    args = parser.parse_args()
    folder = args.run
    if args.artifact_root:
        paths = list(args.artifact_root.rglob('llm_calls.jsonl'))
        if not paths:
            print('SKIPPED: artifact has no LLM call log. No remote audit verification performed.')
            return
        if len(paths) != 1:
            raise ValueError('Expected exactly one LLM log in this artifact.')
        folder = paths[0].parent
    frames, status = load_events(folder)
    if status != 'validated':
        print(f'SKIPPED: {status}; no remote audit verification performed. Run a new forecast with v2 logging.')
        return
    if not (args.upload or args.verify_remote):
        print('PASS: local audit checks. No Hopsworks connection or upload.')
        return
    from sync_retraining_snapshot import connect
    lock = folder / '.agent_log_sync.lock'
    with lock.open('x', encoding='utf-8') as handle:
        handle.write('Inspect remote jobs before retrying an interrupted upload.\n')
    try:
        groups = sync(connect(), frames, folder.name, upload=args.upload)
        receipt = {'status': 'verified', 'run_id': folder.name, 'groups': groups,
                   'verified_at_utc': datetime.now(UTC).isoformat()}
        path = folder/'agent_log_receipt.json'
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
        temporary.replace(path)
        print('SUCCESS: agent logs read-back verified. Receipt:', path)
    finally:
        lock.unlink()


if __name__ == '__main__':
    main()
