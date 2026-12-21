# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261221T212725712020_d08e3196
Hourly interval ends: 22 Dec 2026, 04:00 to 23 Dec 2026, 03:00 PKT.

Temperature: 20.7–26.5 °C.
Humidity: 25.4–47.7%.
Modelled US AQI: 115.5–127.0.
Wind speed: 2.3–5.5 m/s.
Highest UV Index: 5.15.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.0% to 3.1%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (21 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.10 °C and 4.44 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 22 Dec 04:00 to 23 Dec 03:00 PKT — 126.96 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
