# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261229T212644781522_37082c16
Hourly interval ends: 30 Dec 2026, 04:00 to 31 Dec 2026, 03:00 PKT.

Temperature: 15.8–23.2 °C.
Humidity: 24.3–38.8%.
Wind speed: 4.4–8.4 m/s.
Total predicted precipitation: 0.10 mm.
Highest UV Index: 4.67.
Modelled US AQI: 75.0–102.2.
Individual-hour rain probabilities: 0.6% to 17.1%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.08 °C and 1.85 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 31 Dec 01:00 PKT — 102.21 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
