# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261216T213652587436_9158cb7b
Hourly interval ends: 17 Dec 2026, 04:00 to 18 Dec 2026, 03:00 PKT.

Temperature: 21.6–26.8 °C.
Humidity: 35.2–68.1%.
Wind speed: 2.7–6.1 m/s.
Highest UV Index: 5.40.
Modelled US AQI: 85.1–101.4.
Total predicted precipitation: 0.13 mm.
Individual-hour rain probabilities: 0.4% to 7.6%.
Rain-probability calibration is not established.
Wind is forecast most often from N (9 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.00 °C and 0.78 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: no_screening_flags
Flagged metrics: none
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 18 Dec 01:00 PKT — 101.38 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
