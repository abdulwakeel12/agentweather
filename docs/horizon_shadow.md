# Karachi extended forecast experiment

The hourly job fits direct models for only the extra endpoints in the saved
window, usually +25 and +26 hours after the input cutoff. Ridge predicts six
continuous values and two circular components. Logistic regression estimates
rain at or above 0.1 mm. Features end at each training anchor and labels end
at the input cutoff. Historical rows may contain later revisions. ERA5 and
GFS weather are mixed and CAMS values are estimates. The recorded wet count
covers the GFS segment only. Sparse rain and changes of source limit inference.

For new experimental runs, the agent fits the direct models before screening
and reporting. The dashboard reads the resulting 24 future intervals from
forecast.csv plus the saved report metadata. The original lead 1–24 CSV,
ledger and original scores retain their cutoff-based definitions. A failed
fit leaves the whole extension on labeled seven-day estimates excluded from
screening. Invalid timestamps stop publication. Prior runs remain unchanged.

The optional comparison step runs after publication and stores horizon_shadow_v1.json
beside forecast.csv in the existing artifact. It records candidates alongside
the saved seven-day estimates, training counts and SHA-256 hashes. UV is set
to zero at Karachi endpoint hours 21 through 04, with raw predicted UV retained.
This heuristic is local to Karachi. It is not a general sunrise model.

The comparison artifact uses the issued extended values when present.
The extension remains experimental and does not update the model registry.
The existing shadow scorer covers original model horizons only. Extended
targets require a separate comparison once weather references are available.
Retain the artifacts before expiry. Check the step log even on green jobs.

Offline replay prints values only. Run from the repository root:
python -m src.agentweather.models.horizon_shadow --replay PATH_TO_FORECAST_ZIP
