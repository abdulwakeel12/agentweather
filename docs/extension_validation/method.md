# Karachi forecast extensions

The dashboard starts at the next full hour after issuance. With a cutoff two hours before that start, the final two endpoints need leads 25 and 26. The original 24-lead validation excludes them.

This retrospective check uses the existing direct Ridge and logistic regression functions and the deployed UV night rule. Each fit uses hourly values through its origin only. The reference series are ERA5 and CAMS estimates from the saved input history of run 20261215T222652593402_80b6539e. No station observations or real-time publication delays are simulated. No October test outcomes were used.

Each window has 168 successive hourly origins. September 20–26, 2026 UTC is a dry sample. July 10–16 was deliberately selected to include the wettest June–August day by ERA5 total precipitation, July 14. Treat this second window as a stress test. Neither window is a representative annual estimate. Each covers 169 distinct target times because the two leads overlap.

For each endpoint the comparator uses the same hour two through eight days earlier. The one-day lag would still be in the future. Wind direction uses circular errors and excludes calm or undefined cases. Probability uses the Brier score for rain at least 0.1 mm. Blank R² indicates a constant reference series or circular direction. Scores are reported separately from leads 1–24.

Run from the repository root using the saved forecast input_history.csv as HISTORY. Use fresh output directories.

    python backtest_extensions.py HISTORY dry_replay
    python backtest_extensions.py HISTORY wet_replay --start 2026-07-10T00:00Z

The existing evaluation workflow runs evaluate_horizon_shadow.py. Review horizon_scores/scores.json from the evaluation artifact for prospective results when reference data arrive. Keep the experimental label until those results support changing it.
Input history SHA-256  1fd7ef562d87194ba6bdf24e38bc75bf62f83668a12e55a4dfae55693ab5dc1f

## Findings

The direct model had lower error in 16 of 16 dry comparisons and 11 of 16 wet comparisons. Both humidity and wind direction leads favored the seven-day comparator in the wet window. Temperature at lead 26 was essentially tied, with the comparator slightly ahead. The September window had no rain, so low dry-week errors provide no evidence of rain detection. Keep the current models pending prospective evidence.
