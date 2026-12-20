# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261220T232704113797_9edb4d26
Hourly interval ends: 21 Dec 2026, 06:00 to 22 Dec 2026, 05:00 PKT.

Temperature: 20.9–27.0 °C.
Humidity: 46.3–85.1%.
Wind speed: 3.0–6.2 m/s.
Highest UV Index: 4.81.
Modelled US AQI: 95.7–129.1.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.1% to 9.6%.
Rain-probability calibration is not established.
Wind is forecast most often from NW (18 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.12 °C and 1.89 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 21 Dec 06:00 to 21 Dec 17:00 PKT — 129.12 AQI at the most extreme hour.
- High humidity (Review) at 21 Dec 23:00 PKT — 85.09 % at the most extreme hour.
- Elevated air pollution (Review) at 22 Dec 04:00 to 22 Dec 05:00 PKT — 112.73 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
