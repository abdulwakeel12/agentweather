# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20270102T152640186315_cf276f36
Hourly interval ends: 02 Jan 2027, 22:00 to 03 Jan 2027, 21:00 PKT.

Temperature: 19.6–26.1 °C.
Humidity: 22.0–37.3%.
Modelled US AQI: 78.4–114.1.
Wind speed: 3.3–3.6 m/s.
Highest UV Index: 4.88.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.0% to 17.9%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (23 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.08 °C and 1.04 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 03 Jan 12:00 to 03 Jan 21:00 PKT — 114.11 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
