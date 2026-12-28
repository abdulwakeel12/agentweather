# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261228T012707680475_2c93f786
Hourly interval ends: 28 Dec 2026, 08:00 to 29 Dec 2026, 07:00 PKT.

Temperature: 12.7–22.3 °C.
Humidity: 25.0–39.1%.
Modelled US AQI: 94.0–109.8.
Wind speed: 3.0–4.7 m/s.
Highest UV Index: 4.53.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 3.2% to 17.1%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.16 °C and 7.80 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 28 Dec 08:00 to 28 Dec 12:00 PKT — 104.33 AQI at the most extreme hour.
- Elevated air pollution (Review) at 29 Dec 06:00 to 29 Dec 07:00 PKT — 109.76 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
