# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261218T232649073232_41dcbe27
Hourly interval ends: 19 Dec 2026, 06:00 to 20 Dec 2026, 05:00 PKT.

Temperature: 20.0–25.6 °C.
Humidity: 28.9–63.9%.
Modelled US AQI: 112.9–149.2.
Wind speed: 2.2–4.5 m/s.
Highest UV Index: 4.79.
Total predicted precipitation: 0.10 mm.
Individual-hour rain probabilities: 0.0% to 1.4%.
Rain-probability calibration is not established.
Wind is forecast most often from N (11 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.05 °C and 1.69 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: deterministic_template; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 19 Dec 06:00 to 20 Dec 05:00 PKT — 149.16 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
