# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261215T222652593402_80b6539e
Hourly interval ends: 16 Dec 2026, 05:00 to 17 Dec 2026, 04:00 PKT.

Temperature: 20.6–26.4 °C.
Humidity: 31.1–62.1%.
Wind speed: 2.6–5.5 m/s.
Total predicted precipitation: 0.11 mm.
Highest UV Index: 5.06.
Modelled US AQI: 87.8–97.5.
Individual-hour rain probabilities: 0.6% to 10.9%.
Rain-probability calibration is not established.
Wind is forecast most often from NW (9 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.07 °C and 3.83 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: no_screening_flags
Flagged metrics: none
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
No project thresholds crossed.

Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
