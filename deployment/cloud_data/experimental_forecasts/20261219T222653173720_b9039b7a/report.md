# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T222653173720_b9039b7a
Hourly interval ends: 20 Dec 2026, 05:00 to 21 Dec 2026, 04:00 PKT.

Temperature: 20.8–26.5 °C.
Humidity: 43.4–70.0%.
Modelled US AQI: 132.0–151.7.
Wind speed: 1.9–3.8 m/s.
Highest UV Index: 4.75.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 2.1% to 10.8%.
Rain-probability calibration is not established.
Wind directions tied for most frequent are N, NW (7 h each).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.05 °C and 1.03 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Elevated) at 20 Dec 05:00 to 21 Dec 04:00 PKT — 151.66 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
