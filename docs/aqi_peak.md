# Karachi AQI peak experiment

A separate logistic regression for each lead estimates CAMS US AQI ≥151.
The candidate uses current AQI, PM2.5 and PM10, changes over 1, 3, 6 and
24 hours, trailing means over 6, 24 and 72 hours, and Karachi time of day.
Each fit uses only labels at or before the input cutoff. The diagnostic
probability threshold is 0.10. Probabilities are uncalibrated.

The optional step runs after dashboard publication on main. Check the
step itself because errors are nonblocking. Look for aqi_peak_shadow_v1.json
inside the experimental-test artifact alongside forecast.csv. Late generation
is rejected. Existing alerts, dashboard, forecast values and model registry
are unchanged. No external warnings are sent.

## Retrospective evidence

Snapshot experimental-test-49561082853-1.zip. Train through August 31 2026
23:00 UTC. Replay hourly cutoffs from September through December 15 with leads
3–26. Later snapshots can include revisions. The December episode was already
known during design. This is an exploratory simulation, not independent live
validation. Multiple forecasts can cover the same target.

| Method | Hits | Misses | False flags | Positive hours detected at least once |
|---|---:|---:|---:|---:|
| Logistic | 947 | 349 | 579 | 49 of 54 |
| Last AQI held constant | 783 | 513 | 513 | 45 of 54 |

Across 60,468 pairs, 939 of the 947 candidate hits occurred in December.
October had only 8 hits in 168 positive pairs. November had 333 false
flags and no positive reference hours. With cutoff AQI below 151, the
candidate caught 164 of 513 positive pairs, with 484 false flags.
Keep it experimental. Assess new independent peak episodes, false flags,
lead times and calibration before any operational change.

## Commands from repository root

    python -m src.agentweather.models.aqi_peak --replay PATH_TO_FORECAST_ZIP
    python -m src.agentweather.models.aqi_peak --backtest PATH_TO_FORECAST_ZIP
    python -m src.agentweather.models.aqi_peak --score ARTIFACT_FOLDER REFERENCE_CSV

Use the cited snapshot for reproducing the backtest. For prospective scoring
place experimental-test-*.zip files from new runs in one folder. Supply a
later CAMS reference_values.csv with unique valid_time_utc and us_aqi values
covering the target hours. Keep one reference vintage per timestamp.
Missing and future targets remain pending. Replays and duplicate runs are
rejected. Compare persistence on exactly the same pairs. Modelled CAMS
values do not establish accuracy against independent monitoring stations.
