# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T162659956345_1d0ddb21
Hourly interval ends: 19 Dec 2026, 23:00 to 20 Dec 2026, 22:00 PKT.

Temperature: 21.0–26.4 °C.
Humidity: 49.4–81.1%.
Modelled US AQI: 120.8–150.5.
Wind speed: 2.3–4.5 m/s.
Highest UV Index: 4.40.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.1% to 11.3%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (7 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.14 °C and 1.44 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 19 Dec 23:00 to 20 Dec 22:00 PKT — 150.53 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
