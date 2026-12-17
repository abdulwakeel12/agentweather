# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261217T192642461703_4160a5b6
Hourly interval ends: 18 Dec 2026, 02:00 to 19 Dec 2026, 01:00 PKT.

Temperature: 20.8–27.2 °C.
Humidity: 26.7–41.6%.
Wind speed: 3.3–6.2 m/s.
Highest UV Index: 4.88.
Modelled US AQI: 94.5–112.1.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.0% to 2.4%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (24 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.12 °C and 0.77 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: no_screening_flags
Flagged metrics: none
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 19 Dec 00:00 to 19 Dec 01:00 PKT — 112.14 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
