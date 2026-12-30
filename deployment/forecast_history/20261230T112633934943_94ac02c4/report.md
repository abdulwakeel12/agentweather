# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261230T112633934943_94ac02c4
Hourly interval ends: 30 Dec 2026, 18:00 to 31 Dec 2026, 17:00 PKT.

Temperature: 16.1–21.5 °C.
Humidity: 14.0–38.5%.
Modelled US AQI: 70.7–83.9.
Wind speed: 5.5–9.2 m/s.
Highest UV Index: 4.62.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.7% to 39.4%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.17 °C and 2.80 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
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
