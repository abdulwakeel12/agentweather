# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261218T152652553051_d744f6b0
Hourly interval ends: 18 Dec 2026, 22:00 to 19 Dec 2026, 21:00 PKT.

Temperature: 19.2–25.2 °C.
Humidity: 33.8–48.7%.
Modelled US AQI: 111.0–128.9.
Wind speed: 2.4–4.5 m/s.
Highest UV Index: 4.68.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.0% to 20.7%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (8 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.21 °C and 6.04 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 18 Dec 22:00 to 19 Dec 21:00 PKT — 128.90 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
