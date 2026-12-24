# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261224T112648318689_b8854268
Hourly interval ends: 24 Dec 2026, 18:00 to 25 Dec 2026, 17:00 PKT.

Temperature: 17.5–24.4 °C.
Humidity: 14.5–45.6%.
Modelled US AQI: 101.0–110.8.
Wind speed: 1.9–4.5 m/s.
Highest UV Index: 4.72.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.1% to 12.2%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.07 °C and 0.94 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 24 Dec 18:00 to 25 Dec 09:00 PKT — 104.09 AQI at the most extreme hour.
- Elevated air pollution (Review) at 25 Dec 11:00 to 25 Dec 17:00 PKT — 110.76 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
