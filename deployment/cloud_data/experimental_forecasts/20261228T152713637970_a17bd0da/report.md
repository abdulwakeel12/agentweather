# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261228T152713637970_a17bd0da
Hourly interval ends: 28 Dec 2026, 22:00 to 29 Dec 2026, 21:00 PKT.

Temperature: 14.7–22.4 °C.
Humidity: 24.9–38.0%.
Modelled US AQI: 89.8–97.5.
Wind speed: 2.3–4.8 m/s.
Highest UV Index: 4.89.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 0.2% to 16.0%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (21 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.22 °C and 6.81 AQI points in absolute terms. These changes compare predictions, not measured errors.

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
