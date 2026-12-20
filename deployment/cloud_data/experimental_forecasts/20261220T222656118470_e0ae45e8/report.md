# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261220T222656118470_e0ae45e8
Hourly interval ends: 21 Dec 2026, 05:00 to 22 Dec 2026, 04:00 PKT.

Temperature: 21.3–26.9 °C.
Humidity: 41.0–82.9%.
Modelled US AQI: 96.7–133.3.
Wind speed: 3.4–6.2 m/s.
Highest UV Index: 5.04.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.2% to 10.0%.
Rain-probability calibration is not established.
Wind is forecast most often from NW (19 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.05 °C and 4.49 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 21 Dec 05:00 to 21 Dec 18:00 PKT — 133.26 AQI at the most extreme hour.
- Elevated air pollution (Review) at 22 Dec 03:00 to 22 Dec 04:00 PKT — 114.91 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
