"""Read the previously published run from Hopsworks into a per-job cache."""
import json
import re
import sys
from pathlib import Path

from src.agentweather.storage.forecast_ledger import GROUP, VERSION, build_ledger, verify_rows
from sync_retraining_snapshot import connect, read_with_retry


def restore(folder, cache):
    cache.unlink(missing_ok=True)
    publication = folder / 'publication.json'
    if not publication.exists():
        print('No previous publication.')
        return
    rid = json.loads(publication.read_bytes())['run_id']
    if not re.fullmatch(r'\d{8}T\d{12}_[a-f0-9]{8}', rid):
        raise ValueError('Bad publication ID')
    expected = build_ledger(folder / 'experimental_forecasts' / rid)
    group = connect().get_feature_group(name=GROUP, version=VERSION)
    remote = read_with_retry(group.select_all().filter(group['run_id'] == rid), GROUP)
    verify_rows(remote, expected)
    remote.to_csv(cache, index=False)
    print('Verified previous run in Hopsworks:', rid)


if __name__ == '__main__':
    restore(Path('deployment/cloud_data'), Path(sys.argv[1]))
