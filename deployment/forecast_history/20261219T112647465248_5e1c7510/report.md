# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T112647465248_5e1c7510
Hourly interval ends: 19 Dec 2026, 18:00 to 20 Dec 2026, 17:00 PKT.

Temperature: 20.9–26.3 °C.
Humidity: 45.5–83.7%.
Modelled US AQI: 127.3–151.9.
Wind speed: 2.5–3.7 m/s.
Highest UV Index: 4.73.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.1% to 5.2%.
Rain-probability calibration is not established.
Wind is forecast most often from SW (7 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.16 °C and 3.45 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Elevated) at 19 Dec 18:00 to 20 Dec 17:00 PKT — 151.87 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
