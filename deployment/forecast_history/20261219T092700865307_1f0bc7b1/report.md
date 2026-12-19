# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261219T092700865307_1f0bc7b1
Hourly interval ends: 19 Dec 2026, 16:00 to 20 Dec 2026, 15:00 PKT.

Temperature: 20.8–26.0 °C.
Humidity: 42.2–83.1%.
Wind speed: 2.4–4.3 m/s.
Highest UV Index: 4.57.
Modelled US AQI: 120.8–151.4.
Total predicted precipitation: 0.12 mm.
Individual-hour rain probabilities: 1.0% to 9.3%.
Rain-probability calibration is not established.
Wind is forecast most often from N (7 of 24 hours with a bearing).
First 22 hours use selected models. Final 2 hours use experimental Ridge and logistic regression forecasts. All 24 hours are screened. The extended hours are unvalidated and excluded from original model scores.
Forecast revisions compare the original model horizons.
Across 24 matching hours, forecasts changed by an average of 0.02 °C and 3.85 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: review_distribution_changes
Flagged metrics: humidity_pct
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Elevated) at 19 Dec 16:00 to 20 Dec 15:00 PKT — 151.44 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
