# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261228T202700093939_04a3144b
Hourly interval ends: 29 Dec 2026, 03:00 to 30 Dec 2026, 02:00 PKT.

Temperature: 14.4–22.3 °C.
Humidity: 20.4–38.7%.
Wind speed: 2.9–4.5 m/s.
Highest UV Index: 4.90.
Modelled US AQI: 78.8–105.9.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 1.4% to 15.8%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.22 °C and 4.79 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 29 Dec 21:00 to 30 Dec 00:00 PKT — 105.88 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
