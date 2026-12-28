# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261228T002656926781_7463ec61
Hourly interval ends: 28 Dec 2026, 07:00 to 29 Dec 2026, 06:00 PKT.

Temperature: 13.0–22.2 °C.
Humidity: 23.8–39.1%.
Modelled US AQI: 100.6–110.7.
Wind speed: 2.6–4.6 m/s.
Highest UV Index: 4.65.
Total predicted precipitation: 0.13 mm.
Individual-hour rain probabilities: 3.8% to 17.2%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.21 °C and 4.27 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 28 Dec 07:00 to 29 Dec 02:00 PKT — 109.07 AQI at the most extreme hour.
- Elevated air pollution (Review) at 29 Dec 05:00 to 29 Dec 06:00 PKT — 110.66 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
