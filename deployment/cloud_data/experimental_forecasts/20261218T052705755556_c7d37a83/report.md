# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261218T052705755556_c7d37a83
Hourly interval ends: 18 Dec 2026, 12:00 to 19 Dec 2026, 11:00 PKT.

Temperature: 19.8–26.6 °C.
Humidity: 21.4–42.9%.
Modelled US AQI: 109.4–120.2.
Wind speed: 3.3–6.0 m/s.
Highest UV Index: 4.81.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.1% to 12.0%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.06 °C and 2.10 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 18 Dec 12:00 to 19 Dec 11:00 PKT — 120.16 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
