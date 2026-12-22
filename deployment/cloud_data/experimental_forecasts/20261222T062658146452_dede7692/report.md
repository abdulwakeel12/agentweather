# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261222T062658146452_dede7692
Hourly interval ends: 22 Dec 2026, 13:00 to 23 Dec 2026, 12:00 PKT.

Temperature: 19.2–25.8 °C.
Humidity: 16.9–48.7%.
Modelled US AQI: 90.8–124.6.
Wind speed: 3.8–6.4 m/s.
Highest UV Index: 4.56.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.1% to 16.3%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.10 °C and 4.46 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 22 Dec 13:00 to 22 Dec 16:00 PKT — 106.07 AQI at the most extreme hour.
- Elevated air pollution (Review) at 23 Dec 11:00 to 23 Dec 12:00 PKT — 124.60 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
