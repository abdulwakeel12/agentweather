# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261221T063834423795_875295c5
Hourly interval ends: 21 Dec 2026, 13:00 to 22 Dec 2026, 12:00 PKT.

Temperature: 21.5–26.6 °C.
Humidity: 24.7–85.0%.
Wind speed: 3.7–6.5 m/s.
Highest UV Index: 4.76.
Modelled US AQI: 100.3–118.8.
Total predicted precipitation: 0.14 mm.
Individual-hour rain probabilities: 0.3% to 9.7%.
Rain-probability calibration is not established.
Wind is forecast most often from N (17 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.28 °C and 2.91 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 21 Dec 13:00 to 22 Dec 02:00 PKT — 118.79 AQI at the most extreme hour.
- High humidity (Review) at 22 Dec 00:00 PKT — 85.01 % at the most extreme hour.
- Elevated air pollution (Review) at 22 Dec 08:00 to 22 Dec 12:00 PKT — 113.98 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
