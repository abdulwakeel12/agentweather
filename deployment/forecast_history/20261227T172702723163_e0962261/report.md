# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261227T172702723163_e0962261
Hourly interval ends: 28 Dec 2026, 00:00 to 28 Dec 2026, 23:00 PKT.

Temperature: 13.0–22.0 °C.
Humidity: 23.4–38.0%.
Modelled US AQI: 101.7–113.8.
Wind speed: 2.6–4.4 m/s.
Highest UV Index: 4.83.
Total predicted precipitation: 0.13 mm.
Individual-hour rain probabilities: 0.0% to 9.0%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (16 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.20 °C and 4.50 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 28 Dec 00:00 to 28 Dec 23:00 PKT — 113.79 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
