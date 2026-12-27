# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261227T132651844492_f5a1a1b9
Hourly interval ends: 27 Dec 2026, 20:00 to 28 Dec 2026, 19:00 PKT.

Temperature: 13.4–22.2 °C.
Humidity: 18.7–36.7%.
Modelled US AQI: 89.1–106.2.
Wind speed: 2.3–4.2 m/s.
Highest UV Index: 4.81.
Total predicted precipitation: 0.14 mm.
Individual-hour rain probabilities: 0.0% to 3.6%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (20 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.52 °C and 5.29 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 28 Dec 18:00 to 28 Dec 19:00 PKT — 106.22 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
