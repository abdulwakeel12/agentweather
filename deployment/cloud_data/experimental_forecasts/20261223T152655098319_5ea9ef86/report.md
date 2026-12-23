# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261223T152655098319_5ea9ef86
Hourly interval ends: 23 Dec 2026, 22:00 to 24 Dec 2026, 21:00 PKT.

Temperature: 17.2–23.3 °C.
Humidity: 30.6–49.8%.
Modelled US AQI: 105.9–120.0.
Wind speed: 3.3–4.7 m/s.
Highest UV Index: 4.73.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.0% to 13.1%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (10 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.27 °C and 2.28 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 23 Dec 22:00 to 24 Dec 21:00 PKT — 119.96 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
