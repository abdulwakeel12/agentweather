# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261226T072650965446_1749e057
Hourly interval ends: 26 Dec 2026, 14:00 to 27 Dec 2026, 13:00 PKT.

Temperature: 14.8–22.2 °C.
Humidity: 17.2–52.6%.
Modelled US AQI: 87.9–95.0.
Wind speed: 3.8–5.3 m/s.
Highest UV Index: 4.89.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.0% to 3.4%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (20 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.31 °C and 0.68 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
No project thresholds crossed.

Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
