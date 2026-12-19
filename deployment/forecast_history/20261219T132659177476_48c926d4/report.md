# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T132659177476_48c926d4
Hourly interval ends: 19 Dec 2026, 20:00 to 20 Dec 2026, 19:00 PKT.

Temperature: 21.0–26.4 °C.
Humidity: 50.1–83.8%.
Modelled US AQI: 125.4–151.5.
Wind speed: 2.6–4.1 m/s.
Highest UV Index: 4.46.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.1% to 3.8%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (7 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.10 °C and 0.54 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Elevated) at 19 Dec 20:00 to 20 Dec 19:00 PKT — 151.45 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
