# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261223T102651200581_879e0f15
Hourly interval ends: 23 Dec 2026, 17:00 to 24 Dec 2026, 16:00 PKT.

Temperature: 17.8–24.4 °C.
Humidity: 28.5–46.2%.
Modelled US AQI: 111.6–121.7.
Wind speed: 2.4–4.8 m/s.
Highest UV Index: 4.51.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.0% to 12.2%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (19 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. Forecast leads 25 and 26 were backtested separately on one dry week and one wet week. Live accuracy remains unverified. Original model scores exclude the extended hours.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.05 °C and 1.92 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct, us_aqi, pm2_5_ug_m3
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 23 Dec 17:00 to 24 Dec 16:00 PKT — 121.70 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
