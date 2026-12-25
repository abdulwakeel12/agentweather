# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261225T022653610901_e2398c08
Hourly interval ends: 25 Dec 2026, 09:00 to 26 Dec 2026, 08:00 PKT.

Temperature: 17.0–23.6 °C.
Humidity: 26.1–41.1%.
Modelled US AQI: 92.2–105.7.
Wind speed: 2.3–4.0 m/s.
Highest UV Index: 4.74.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.1% to 17.6%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.14 °C and 1.03 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 25 Dec 09:00 to 25 Dec 11:00 PKT — 102.45 AQI at the most extreme hour.
- Elevated air pollution (Review) at 26 Dec 07:00 to 26 Dec 08:00 PKT — 105.74 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
