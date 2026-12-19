# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T002656141181_598e9214
Hourly interval ends: 19 Dec 2026, 07:00 to 20 Dec 2026, 06:00 PKT.

Temperature: 20.1–25.6 °C.
Humidity: 29.0–66.5%.
Modelled US AQI: 113.4–149.4.
Wind speed: 2.2–4.5 m/s.
Highest UV Index: 4.88.
Total predicted precipitation: 0.09 mm.
Individual-hour rain probabilities: 0.0% to 1.6%.
Rain-probability calibration is not established.
Wind directions tied for most frequent are N, NW (11 h each).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.09 °C and 1.23 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 19 Dec 07:00 to 20 Dec 06:00 PKT — 149.38 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
