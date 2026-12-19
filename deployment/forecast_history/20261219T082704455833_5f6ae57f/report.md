# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T082704455833_5f6ae57f
Hourly interval ends: 19 Dec 2026, 15:00 to 20 Dec 2026, 14:00 PKT.

Temperature: 20.8–26.0 °C.
Humidity: 41.6–82.0%.
Modelled US AQI: 121.0–151.0.
Wind speed: 2.3–4.5 m/s.
Highest UV Index: 4.76.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 0.3% to 6.5%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (8 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.05 °C and 2.35 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 19 Dec 15:00 to 20 Dec 14:00 PKT — 150.99 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
