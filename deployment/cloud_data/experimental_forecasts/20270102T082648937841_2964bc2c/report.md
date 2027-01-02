# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20270102T082648937841_2964bc2c
Hourly interval ends: 02 Jan 2027, 15:00 to 03 Jan 2027, 14:00 PKT.

Temperature: 19.4–25.6 °C.
Humidity: 10.7–38.2%.
Modelled US AQI: 80.1–109.4.
Wind speed: 3.4–4.3 m/s.
Highest UV Index: 4.64.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.2% to 15.6%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (23 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.04 °C and 1.81 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 03 Jan 06:00 to 03 Jan 14:00 PKT — 109.38 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
