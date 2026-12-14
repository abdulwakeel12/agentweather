# Forecast Ledger Setup and Verification

The forecast ledger stores model predictions and baselines in Hopsworks. The experimental graph reads the previous published forecast separately. A verified handoff confirms that the graph compared forecasts. Only a successful remote read-back confirms that the selected run is stored in Hopsworks.

## Offline checks

Run these commands from the repository root in the activated Python environment.

```powershell
python -m unittest -v tests.test_forecast_ledger tests.test_ledger_context
python forecast_ledger.py --help
```

To validate a downloaded forecast artifact, extract it and replace the example directory below. The folder must contain exactly one execution_log.json and the corresponding forecast files.

```powershell
python forecast_ledger.py --artifact-root "data/recovery/YOUR_EXTRACTED_ARTIFACT"
```

The default mode checks files locally. The implementation lives in [forecast_ledger.py](../src/agentweather/storage/forecast_ledger.py). The [root command](../forecast_ledger.py) preserves the workflow interface. Remote operations reuse [the snapshot connection helper](../sync_retraining_snapshot.py).

## Record layout

The offline feature group is `aw_forecast_ledger` version 1. Each complete run has 576 unique records keyed by `record_id`. There are 24 horizons, eight outputs and three methods. The selected models produce 192 predictions and the persistence and previous-day baselines contribute 384 more.

Outputs cover AQI, temperature, precipitation amount, rain probability, humidity, UV index, wind speed and wind direction. An unavailable wind direction is recorded as missing with a reason. A forecast revision compares predictions for matching hours. Measuring accuracy requires reference outcomes.

## Remote verification and recovery

During a compute freeze, use the offline checks above. A manual dispatch of [Sync Forecast Ledger](../.github/workflows/sync_forecast_ledger.yml) can upload records even when automatic synchronization is disabled.

When writes are authorized and compute is available, select a successful Test Experimental Forecast run with an unexpired artifact. Enter the numeric source run ID from its Actions URL in the manual sync workflow. The workflow uses HOPSWORKS_HOST and HOPSWORKS_PROJECT repository variables and the HOPSWORKS_API_KEY secret.

Check the sync job for `SUCCESS: ledger read-back verified` and inspect `forecast_ledger_receipt.json` for the selected run. A successful forecast job or an existing feature group alone cannot establish persistence. After verifying the first upload, setting ENABLE_FORECAST_LEDGER to true enables automatic sync for qualifying successful runs. Earlier runs require separate recovery.

For the local command, `--verify-remote` reads Hopsworks and writes a local receipt on success. The `--upload` flag permits remote writes. Run one writer at a time. The uploader checks existing records, rejects conflicts and duplicates, inserts missing rows and verifies the complete batch. A timeout may leave a write in progress. Inspect the remote job and verify the stored rows before retrying. Keep existing feature groups intact during diagnosis.
