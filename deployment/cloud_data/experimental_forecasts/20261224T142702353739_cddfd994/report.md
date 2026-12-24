# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261224T142702353739_cddfd994
Hourly interval ends: 24 Dec 2026, 21:00 to 25 Dec 2026, 20:00 PKT.

Temperature: 17.6–24.0 °C.
Humidity: 27.8–42.2%.
Modelled US AQI: 96.0–103.7.
Wind speed: 2.8–4.4 m/s.
Highest UV Index: 4.65.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.0% to 13.5%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (17 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.19 °C and 2.55 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 24 Dec 21:00 to 24 Dec 23:00 PKT — 103.68 AQI at the most extreme hour.
- Elevated air pollution (Review) at 25 Dec 19:00 PKT — 101.15 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
