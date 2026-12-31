# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261231T062701547244_40907988
Hourly interval ends: 31 Dec 2026, 13:00 to 01 Jan 2027, 12:00 PKT.

Temperature: 15.8–21.5 °C.
Humidity: 17.3–39.8%.
Modelled US AQI: 90.0–108.6.
Wind speed: 4.3–6.4 m/s.
Highest UV Index: 4.51.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 2.3% to 36.9%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (22 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.22 °C and 1.90 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 31 Dec 23:00 to 01 Jan 12:00 PKT — 108.59 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
