# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261218T022659318038_d82bef88
Hourly interval ends: 18 Dec 2026, 09:00 to 19 Dec 2026, 08:00 PKT.

Temperature: 19.9–26.6 °C.
Humidity: 25.7–43.4%.
Modelled US AQI: 110.3–117.0.
Wind speed: 3.3–6.3 m/s.
Highest UV Index: 5.28.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.0% to 2.0%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.14 °C and 1.34 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 18 Dec 09:00 to 19 Dec 08:00 PKT — 117.04 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
