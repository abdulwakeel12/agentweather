# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261218T202642385238_96dd8253
Hourly interval ends: 19 Dec 2026, 03:00 to 20 Dec 2026, 02:00 PKT.

Temperature: 19.6–25.4 °C.
Humidity: 29.7–57.6%.
Modelled US AQI: 108.0–144.3.
Wind speed: 2.3–4.4 m/s.
Highest UV Index: 4.73.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 0.1% to 2.5%.
Rain-probability calibration is not established.
Wind directions tied for most frequent are W, NW (7 h each).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.11 °C and 1.82 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 19 Dec 03:00 to 20 Dec 02:00 PKT — 144.29 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
