# AgentWeather cloud completion checks

## Read-only evidence

Run from the repository root after updating main. The script reads public Actions metadata and checks saved summaries against local manifests. It excludes the initial 43 bundled results. Zero additional summaries means publication remains unverified. Check the evaluation logs for pending data or no eligible runs. Use the offline flag to skip GitHub requests.

    python scripts/check_internship.py
    python scripts/check_internship.py --offline

Extract a single successful experimental-test ZIP to an empty folder and use its path in PowerShell.

    $folder = "D:\path\to\extracted-artifact"
    python forecast_ledger.py --artifact-root "$folder"
    python sync_agent_logs.py --artifact-root "$folder"

Run 49662834228 produced 576 ledger records and four events for two calls. If credentials and quota are available, verify existing remote rows separately.

    python forecast_ledger.py --artifact-root "$folder" --verify-remote
    python sync_agent_logs.py --artifact-root "$folder" --verify-remote

## Restore one service at a time

These actions consume external resources. They are outside the installer. Keep keys private. Record run URLs, source IDs and read-back receipts.

1. **Hopsworks.** Inspect the failed materialization job and available resources. Check aw_rt_train_x_46c503fd1fc763bb and the other three tables. Never retry an uncertain insert blindly. Recovery mode expects a complete remote snapshot. For missing tables, reconcile the earlier attempt before starting a fresh manual candidate run.
2. **Ledger and calls.** After checking for partial writes, use Sync Forecast Ledger and Sync Agent Logs with a valid source_run_id whose artifact remains available. Verify all 576 original rows, call IDs and statuses. A successful call cannot demonstrate failure-row persistence. Check a genuine failure separately. Enable ENABLE_FORECAST_LEDGER and ENABLE_AGENT_LOG_SYNC individually only after read-back.
3. **Drift log.** Preview a single drift-events JSONL with python manual_drift_sync.py PATH. Use its printed digest with --confirm only when ready for a remote write. Verify aw_drift_log v1 rows. ENABLE_DRIFT_LOG_SYNC=true opts into future first attempts. Leave it unset during the freeze. Check both input and model-error sources. Reconcile skipped jobs manually. Set false to pause future jobs and check in-flight activity.
4. **Ingestion.** Identify the existing hourly dispatch source before adding schedules. The separate collection workflow uploads weather and air tables. Verify raw and engineered feature rows by timestamp. Reuse the training schema in hourly storage, test inference from stored features and verify the managed trigger.
5. **Training.** Run one controlled manual candidate after storage recovery. Check the snapshot, split, scores and registry evidence before ENABLE_DAILY_RETRAINING=true. Scheduled training currently fits Ridge only. Retain a comparison of statistical, classical and deep models. Confirm recurring training coverage for all required families.
6. **Drift training.** Preserve agentweather-drift-state. Keep DRIFT_TRAINING_MODE=frozen during resource limits. After a manual training pass, test enabled mode with a real eligible decision. Verify two qualifying metrics, freshness, cooldown, deduplication, team notification and the resulting candidate run.
7. **Promotion.** Demonstrate rejection of a weaker candidate and a controlled registry switch only after better independent validation. Verify the selected version and rollback. The existing Ridge review gate alone does not deploy.
8. **Shared state and reporting.** Connect the graph to verified remote ledger state and handle sync delays. Preserve extended endpoints alongside original scores. Confirm daily and new-alert report behavior against the brief. Current reports run per forecast.
9. **Submission.** Test the app signed out, confirm a newly published evaluation, update the report with receipts and submit the GitHub repository link as directed.
