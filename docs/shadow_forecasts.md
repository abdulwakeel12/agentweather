# Shadow forecasts

After dashboard validation or publication, the experimental forecast job saves
`shadow_v1.json` beside the raw forecast in the existing GitHub Actions artifact.
No shadow values go to the dashboard, ledger, hazard rules or training jobs.
Only complete future hours at shadow creation are included, normally 22.
The supplemental estimates beyond model coverage are excluded.

For each target, retain the selected prediction, persistence and previous-day
values. UV uses 25% random forest and 75% previous day. Temperature compares
the full-day and morning-only Karachi adjustments. Wind speed compares a
50/50 baseline average against 25% LSTM plus 37.5% of each baseline.
Wind direction remains unchanged.

The evaluation job scores eligible main runs when their normal evaluation is
available. It writes `shadow_scores_v1.json` alongside `comparison_by_target.csv`
in the evaluation artifact. It checks inputs and the v1 formulas, then uses the
same scored targets for every candidate within a metric. Missing references
are omitted. Check n before comparing RMSE or MAE. Scores use UV index units,
degrees Celsius and m/s respectively. ERA5 and CAMS are reference products.
These are per-run scores. Repeated checks can replace partial results, so use
the latest successful check per run. Keep the v1 formulas stable while v1
artifacts are being evaluated. New formulas should get a new version.

Both steps allow the main workflow to finish if shadow processing fails.
Inspect their logs and artifacts separately. A green workflow alone does
not verify shadow generation. Older artifacts without predictions are skipped.
Feature branch runs validate generation only. The evaluator selects main runs.
Artifacts expire after 30 days. There is no automatic promotion or backfill.
