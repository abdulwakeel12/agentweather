# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261221T132636668297_72a449ae
Hourly interval ends: 21 Dec 2026, 20:00 to 22 Dec 2026, 19:00 PKT.

Temperature: 21.9–27.1 °C.
Humidity: 29.8–63.2%.
Modelled US AQI: 111.6–117.4.
Wind speed: 2.7–5.2 m/s.
Highest UV Index: 4.88.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 0.1% to 9.5%.
Rain-probability calibration is not established.
Wind directions tied for most frequent are N, NE (9 h each).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.23 °C and 1.82 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 21 Dec 20:00 to 22 Dec 19:00 PKT — 117.40 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
