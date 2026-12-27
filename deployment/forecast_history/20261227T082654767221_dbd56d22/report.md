# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261227T082654767221_dbd56d22
Hourly interval ends: 27 Dec 2026, 15:00 to 28 Dec 2026, 14:00 PKT.

Temperature: 12.7–20.6 °C.
Humidity: 5.6–44.2%.
Modelled US AQI: 96.3–109.5.
Wind speed: 2.8–4.3 m/s.
Highest UV Index: 4.86.
Total predicted precipitation: 0.13 mm.
Individual-hour rain probabilities: 2.2% to 10.2%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.08 °C and 1.61 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 27 Dec 20:00 to 28 Dec 08:00 PKT — 103.26 AQI at the most extreme hour.
- Elevated air pollution (Review) at 28 Dec 11:00 to 28 Dec 14:00 PKT — 109.51 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
