# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261227T152656764620_b1ad851b
Hourly interval ends: 27 Dec 2026, 22:00 to 28 Dec 2026, 21:00 PKT.

Temperature: 13.1–22.0 °C.
Humidity: 23.1–37.0%.
Wind speed: 2.8–4.6 m/s.
Total predicted precipitation: 0.13 mm.
Individual-hour rain probabilities: 0.0% to 5.0%.
Highest UV Index: 4.90.
Modelled US AQI: 98.2–103.5.
Rain-probability calibration is not established.
Wind is forecast most often from NE (17 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.27 °C and 4.85 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 28 Dec 06:00 to 28 Dec 19:00 PKT — 103.46 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
