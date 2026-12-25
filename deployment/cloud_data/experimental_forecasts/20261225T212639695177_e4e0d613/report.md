# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261225T212639695177_e4e0d613
Hourly interval ends: 26 Dec 2026, 04:00 to 27 Dec 2026, 03:00 PKT.

Temperature: 16.8–23.4 °C.
Humidity: 35.0–50.3%.
Modelled US AQI: 86.9–107.9.
Wind speed: 2.5–5.1 m/s.
Highest UV Index: 4.76.
Total predicted precipitation: 0.13 mm.
Individual-hour rain probabilities: 3.5% to 15.8%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (11 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.14 °C and 2.14 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 26 Dec 11:00 to 27 Dec 01:00 PKT — 107.86 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
