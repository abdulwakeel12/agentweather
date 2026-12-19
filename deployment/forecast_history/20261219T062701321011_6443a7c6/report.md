# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T062701321011_6443a7c6
Hourly interval ends: 19 Dec 2026, 13:00 to 20 Dec 2026, 12:00 PKT.

Temperature: 20.8–25.7 °C.
Humidity: 42.2–79.9%.
Modelled US AQI: 120.0–149.9.
Wind speed: 2.5–5.0 m/s.
Highest UV Index: 4.64.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.7% to 8.1%.
Rain-probability calibration is not established.
Wind is forecast most often from N (14 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.04 °C and 1.98 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 19 Dec 13:00 to 20 Dec 12:00 PKT — 149.91 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
