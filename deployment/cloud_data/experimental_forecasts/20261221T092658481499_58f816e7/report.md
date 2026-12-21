# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261221T092658481499_58f816e7
Hourly interval ends: 21 Dec 2026, 16:00 to 22 Dec 2026, 15:00 PKT.

Temperature: 21.5–27.1 °C.
Humidity: 26.2–84.0%.
Modelled US AQI: 110.5–126.5.
Wind speed: 2.6–4.4 m/s.
Highest UV Index: 4.85.
Total predicted precipitation: 0.14 mm.
Individual-hour rain probabilities: 0.6% to 12.0%.
Rain-probability calibration is not established.
Wind directions tied for most frequent are N, NE (12 h each).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.03 °C and 3.50 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 21 Dec 16:00 to 22 Dec 15:00 PKT — 126.48 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
