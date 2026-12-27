# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261226T232654160468_f509660d
Hourly interval ends: 27 Dec 2026, 06:00 to 28 Dec 2026, 05:00 PKT.

Temperature: 12.5–20.7 °C.
Humidity: 19.4–46.9%.
Modelled US AQI: 90.9–103.5.
Wind speed: 2.8–4.8 m/s.
Highest UV Index: 4.95.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 0.0% to 4.8%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (21 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.56 °C and 1.92 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 27 Dec 18:00 to 28 Dec 03:00 PKT — 103.51 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
