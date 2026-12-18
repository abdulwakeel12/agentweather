# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261218T142656457555_74923d0e
Hourly interval ends: 18 Dec 2026, 21:00 to 19 Dec 2026, 20:00 PKT.

Temperature: 19.4–25.3 °C.
Humidity: 32.8–47.2%.
Modelled US AQI: 112.2–121.8.
Wind speed: 2.5–4.5 m/s.
Highest UV Index: 4.40.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.0% to 22.3%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (10 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.03 °C and 2.33 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 18 Dec 21:00 to 19 Dec 20:00 PKT — 121.79 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
