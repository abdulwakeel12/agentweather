# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261218T192635244955_7f75e7a2
Hourly interval ends: 19 Dec 2026, 02:00 to 20 Dec 2026, 01:00 PKT.

Temperature: 19.5–25.3 °C.
Humidity: 30.4–56.4%.
Wind speed: 2.3–4.4 m/s.
Highest UV Index: 4.74.
Modelled US AQI: 108.8–142.6.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.2% to 9.2%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (7 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.06 °C and 1.26 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 19 Dec 02:00 to 20 Dec 01:00 PKT — 142.55 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
