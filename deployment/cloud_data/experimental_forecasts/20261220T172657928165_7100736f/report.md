# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261220T172657928165_7100736f
Hourly interval ends: 21 Dec 2026, 00:00 to 21 Dec 2026, 23:00 PKT.

Temperature: 21.3–26.9 °C.
Humidity: 32.0–71.6%.
Modelled US AQI: 105.7–144.2.
Wind speed: 2.9–5.9 m/s.
Highest UV Index: 4.70.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 0.1% to 11.4%.
Rain-probability calibration is not established.
Wind is forecast most often from NW (15 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.06 °C and 1.67 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 21 Dec 00:00 to 21 Dec 23:00 PKT — 144.21 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
