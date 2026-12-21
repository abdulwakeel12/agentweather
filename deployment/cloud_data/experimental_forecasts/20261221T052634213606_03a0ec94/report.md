# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261221T052634213606_03a0ec94
Hourly interval ends: 21 Dec 2026, 12:00 to 22 Dec 2026, 11:00 PKT.

Temperature: 21.1–26.2 °C.
Humidity: 40.0–85.2%.
Modelled US AQI: 98.9–127.2.
Wind speed: 3.9–6.5 m/s.
Highest UV Index: 4.85.
Total predicted precipitation: 0.15 mm.
Individual-hour rain probabilities: 0.1% to 9.1%.
Rain-probability calibration is not established.
Wind is forecast most often from N (21 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.12 °C and 4.29 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 21 Dec 12:00 to 22 Dec 01:00 PKT — 127.17 AQI at the most extreme hour.
- High humidity (Review) at 21 Dec 20:00 to 21 Dec 21:00 PKT — 85.16 % at the most extreme hour.
- Elevated air pollution (Review) at 22 Dec 10:00 to 22 Dec 11:00 PKT — 112.60 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
