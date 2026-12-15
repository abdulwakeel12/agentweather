# Karachi alert and agent review

## What the evidence supports

Across 43 published forecasts issued 28 November to 3 December 2026 PKT,
the model identified broad AQI review conditions well but consistently
underestimated the highest AQI values. The largest prediction was 129.42,
while CAMS reached 176. These results support a review of peak prediction
errors before changing the alert policy.

| Condition | Comparable pairs | Hits | False flags | Misses | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| AQI ≥ 101 | 946 | 772 | 4 | 1 | 99.5% | 99.9% |
| AQI ≥ 151 | 946 | 0 | 0 | 186 | Undefined | 0% |
| Humidity ≥ 85% | 682 | 0 | 0 | 4 | Undefined | 0% |
| Humidity ≥ 95% | 682 | 0 | 0 | 3 | Undefined | 0% |

The 186 elevated AQI misses cover **21 distinct target hours**. The 946 AQI
pairs span 158 distinct hours. Humidity had 151 distinct matched hours.
Overlapping forecast windows repeat target times. Counts describe individual
forecast decisions. Review and elevated thresholds overlap. Heat, cold, heavy
precipitation, strong wind and UV had no positive reference cases at the
review thresholds. Recall for those conditions is undefined.

The sample uses evaluation artifacts 47499336055, 48580073541 and
48590510387. Each forecast was matched by SHA-256. Only elapsed intervals
starting at or after generation entered the replay. For weather variables
264 pairs lacked references. ERA5 and CAMS provide estimates, with no
independent station validation. This replay applies current project rules,
including to older forecasts generated before agent logging. It cannot
establish alert delivery or validate the new extended hours.

## Agent evidence

Of these 43 runs, 26 recorded LangGraph events for input monitoring,
forecasting, alert policy and reporting. All 26 flagged humidity distribution
changes and used deterministic reports. The other 17 lack equivalent event
evidence. This sample cannot establish workflow reliability across failed runs.

Separately, experimental artifacts 49374166677, 49408325884 and 49561082853
recorded six completed Groq calls for alert explanations and forecast reports.
All six reported success. Median latency was 487 ms (337–773 ms).
This small sample provides no estimate of recovery during an outage.

The 15 December saved AQI drift review reported mean horizon RMSE of 6.68
against a 5.48 review threshold, over 308 pairs and 67 target hours.
A review flag does not confirm a cause. Inspect errors by lead and AQI band,
then assess any proposed correction on a later untouched period.

## Updating the dashboard

Open Experimental recent inputs → Model Performance → Alert quality.
The bundled aggregate is a fixed starting sample. Each new evaluation with
reference_values.csv adds a per-run summary to the publication manifest.
The newest available summary per run takes precedence. The dashboard can
therefore change while this dated report stays fixed. Forecast generation,
hazard thresholds, registry and training settings remain unchanged.
