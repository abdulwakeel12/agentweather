# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261221T082643227990_69c491cd
Hourly interval ends: 21 Dec 2026, 15:00 to 22 Dec 2026, 14:00 PKT.

Temperature: 21.5–26.7 °C.
Humidity: 25.6–84.5%.
Modelled US AQI: 105.5–122.3.
Wind speed: 3.2–5.2 m/s.
Highest UV Index: 4.98.
Total predicted precipitation: 0.15 mm.
Individual-hour rain probabilities: 0.7% to 10.2%.
Rain-probability calibration is not established.
Wind directions tied for most frequent are N, NE (12 h each).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.04 °C and 3.12 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 21 Dec 15:00 to 22 Dec 14:00 PKT — 122.29 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
