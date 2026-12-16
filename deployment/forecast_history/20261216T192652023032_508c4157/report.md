# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261216T192652023032_508c4157
Hourly interval ends: 17 Dec 2026, 02:00 to 18 Dec 2026, 01:00 PKT.

Temperature: 22.0–26.8 °C.
Humidity: 39.8–70.3%.
Wind speed: 3.0–6.3 m/s.
Highest UV Index: 5.06.
Modelled US AQI: 82.5–102.0.
Total predicted precipitation: 0.13 mm.
Individual-hour rain probabilities: 1.1% to 13.2%.
Rain-probability calibration is not established.
Wind is forecast most often from N (8 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.04 °C and 0.89 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: no_screening_flags
Flagged metrics: none
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 17 Dec 22:00 to 17 Dec 23:00 PKT — 101.97 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
