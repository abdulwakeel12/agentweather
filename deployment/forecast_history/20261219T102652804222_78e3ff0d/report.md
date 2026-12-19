# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T102652804222_78e3ff0d
Hourly interval ends: 19 Dec 2026, 17:00 to 20 Dec 2026, 16:00 PKT.

Temperature: 20.8–26.0 °C.
Humidity: 44.2–83.7%.
Modelled US AQI: 125.0–151.5.
Wind speed: 2.4–3.7 m/s.
Highest UV Index: 4.54.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.7% to 9.1%.
Rain-probability calibration is not established.
Wind directions tied for most frequent are N, NE, SW (6 h each).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.01 °C and 1.63 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Elevated) at 19 Dec 17:00 to 20 Dec 16:00 PKT — 151.49 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
