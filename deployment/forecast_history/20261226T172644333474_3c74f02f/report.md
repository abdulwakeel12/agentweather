# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261226T172644333474_3c74f02f
Hourly interval ends: 27 Dec 2026, 00:00 to 27 Dec 2026, 23:00 PKT.

Temperature: 14.2–21.6 °C.
Humidity: 28.6–50.2%.
Wind speed: 2.9–6.2 m/s.
Highest UV Index: 4.98.
Modelled US AQI: 90.6–101.1.
Total predicted precipitation: 0.13 mm.
Individual-hour rain probabilities: 0.0% to 4.9%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (13 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.11 °C and 2.16 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 27 Dec 19:00 to 27 Dec 20:00 PKT — 101.11 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
