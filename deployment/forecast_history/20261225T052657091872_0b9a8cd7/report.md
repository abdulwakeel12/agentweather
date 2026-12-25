# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261225T052657091872_0b9a8cd7
Hourly interval ends: 25 Dec 2026, 12:00 to 26 Dec 2026, 11:00 PKT.

Temperature: 17.5–23.6 °C.
Humidity: 28.3–43.8%.
Wind speed: 2.5–4.0 m/s.
Highest UV Index: 4.70.
Modelled US AQI: 97.7–103.8.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.1% to 19.7%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (23 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.08 °C and 1.47 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 25 Dec 20:00 to 25 Dec 21:00 PKT — 101.07 AQI at the most extreme hour.
- Elevated air pollution (Review) at 26 Dec 03:00 to 26 Dec 11:00 PKT — 103.76 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
