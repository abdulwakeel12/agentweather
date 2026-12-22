# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261222T232712476786_e9aaa3d3
Hourly interval ends: 23 Dec 2026, 06:00 to 24 Dec 2026, 05:00 PKT.

Temperature: 17.6–24.6 °C.
Humidity: 25.5–46.0%.
Modelled US AQI: 106.1–117.3.
Wind speed: 2.5–4.1 m/s.
Highest UV Index: 4.81.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.0% to 11.3%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (20 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.25 °C and 1.46 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 23 Dec 06:00 to 24 Dec 05:00 PKT — 117.35 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
