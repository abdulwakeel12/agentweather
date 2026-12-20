# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261220T112708113466_47d7e3de
Hourly interval ends: 20 Dec 2026, 18:00 to 21 Dec 2026, 17:00 PKT.

Temperature: 21.5–27.0 °C.
Humidity: 36.3–55.8%.
Modelled US AQI: 117.5–149.2.
Wind speed: 2.8–5.7 m/s.
Highest UV Index: 4.74.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 0.1% to 20.2%.
Rain-probability calibration is not established.
Wind is forecast most often from N (8 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.24 °C and 1.16 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 20 Dec 18:00 to 21 Dec 17:00 PKT — 149.25 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
