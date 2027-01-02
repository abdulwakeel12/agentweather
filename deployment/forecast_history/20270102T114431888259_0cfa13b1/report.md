# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20270102T114431888259_0cfa13b1
Hourly interval ends: 02 Jan 2027, 18:00 to 03 Jan 2027, 17:00 PKT.

Temperature: 19.4–25.8 °C.
Humidity: 11.2–37.4%.
Wind speed: 3.7–4.2 m/s.
Highest UV Index: 4.65.
Modelled US AQI: 78.8–108.8.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.0% to 16.7%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Previous forecast comparison unavailable (not_earlier).

Input monitoring: review_distribution_changes
Flagged metrics: temperature_c, humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 03 Jan 09:00 to 03 Jan 17:00 PKT — 108.83 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
