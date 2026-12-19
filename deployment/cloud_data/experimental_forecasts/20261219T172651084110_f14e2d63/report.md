# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T172651084110_f14e2d63
Hourly interval ends: 20 Dec 2026, 00:00 to 20 Dec 2026, 23:00 PKT.

Temperature: 21.0–26.4 °C.
Humidity: 49.3–79.2%.
Wind speed: 1.8–4.3 m/s.
Highest UV Index: 4.56.
Modelled US AQI: 124.8–151.2.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.1% to 7.2%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (7 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.05 °C and 1.99 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Elevated) at 20 Dec 00:00 to 20 Dec 23:00 PKT — 151.15 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
