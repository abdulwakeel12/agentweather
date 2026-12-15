# AgentWeather — Experimental Karachi Forecast

Model estimates, not observations or current warnings.
Accuracy with recent GFS inputs is not established.
Run: 20261215T202657190146_45d82981
Hourly interval ends: 16 Dec 2026, 03:00 to 17 Dec 2026, 02:00 PKT.

Temperature: 20.9–26.3 °C.
Humidity: 34.5–60.5%.
Wind speed: 2.7–5.5 m/s.
Highest UV Index: 5.00.
Modelled US AQI: 93.4–102.4.
Total predicted precipitation: 0.09 mm.
Individual-hour rain probabilities: 0.0% to 11.4%.
Rain-probability calibration is not established.
Wind directions tied for most frequent are N, NW (7 h each).
First 22 intervals use selected models. Final 2 use experimental seven-day same-hour estimates, including historical rain frequency. These extra estimates are unvalidated and excluded from model scores and hazard checks.
Forecast revisions compare the original model horizons.
Across 23 matching hours, forecasts changed by an average of 0.03 °C and 0.67 AQI points in absolute terms. These changes compare predictions, not measured errors.

Input monitoring: no_screening_flags
Flagged metrics: none
Seasonality and source changes can cause distribution differences.
Screening does not measure forecast accuracy or trigger retraining.
Report method: groq_sentence_ordering; factual sentences rendered by code.

### Experimental hazard screening
Project review thresholds only. Check official local advisories.
Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.
- Elevated air pollution (Review) at 16 Dec 03:00 to 16 Dec 09:00 PKT — 102.35 AQI at the most extreme hour.
- Elevated air pollution (Review) at 16 Dec 14:00 to 16 Dec 21:00 PKT — 101.75 AQI at the most extreme hour.


Alert policy explanation:
Experimental flags use fixed project rules. No notifications are sent.
Recent-input accuracy and operational alert policies are not established.
Rain-probability calibration is not established.
