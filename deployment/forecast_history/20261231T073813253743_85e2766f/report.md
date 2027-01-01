# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261231T073813253743_85e2766f
Hourly interval ends: 31 Dec 2026, 14:00 to 01 Jan 2027, 13:00 PKT.

Temperature: 16.0–22.2 °C.
Humidity: 15.3–38.9%.
Modelled US AQI: 88.2–104.4.
Wind speed: 4.2–6.2 m/s.
Highest UV Index: 4.38.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 1.6% to 20.2%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (22 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.39 °C and 4.72 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 01 Jan 04:00 to 01 Jan 13:00 PKT — 104.35 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
