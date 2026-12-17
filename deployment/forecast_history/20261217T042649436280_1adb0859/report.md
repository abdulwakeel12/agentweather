# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261217T042649436280_1adb0859
Hourly interval ends: 17 Dec 2026, 11:00 to 18 Dec 2026, 10:00 PKT.

Temperature: 21.3–26.4 °C.
Humidity: 24.9–68.2%.
Wind speed: 3.4–6.3 m/s.
Highest UV Index: 5.21.
Modelled US AQI: 87.5–103.6.
Total predicted precipitation: 0.11 mm.
Individual-hour rain probabilities: 0.0% to 5.2%.
Rain-probability calibration is not established.
Wind is forecast most often from NE (19 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.05 °C and 1.34 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: no_screening_flags
Flagged metrics: none
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 18 Dec 09:00 to 18 Dec 10:00 PKT — 103.59 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
