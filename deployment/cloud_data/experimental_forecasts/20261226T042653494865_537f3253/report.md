# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261226T042653494865_537f3253
Hourly interval ends: 26 Dec 2026, 11:00 to 27 Dec 2026, 10:00 PKT.

Temperature: 15.1–21.8 °C.
Humidity: 27.0–56.2%.
Modelled US AQI: 92.2–98.9.
Wind speed: 3.2–4.7 m/s.
Highest UV Index: 4.75.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 1.3% to 14.1%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (19 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.25 °C and 0.67 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
No project thresholds crossed.

Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
