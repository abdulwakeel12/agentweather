# AgentWeather | Karachi weather and air-quality forecasting

**10Pearls SHINE · Cohort 10 · Technical report · 16 December 2026**

[Source repository](https://github.com/abdulwakeel12/agentweather) · [Streamlit dashboard](https://abdulwakeel12-agentweather-deploymentdashboard-vkwvrm.streamlit.app/) · [Verified forecast run](https://github.com/abdulwakeel12/agentweather/actions/runs/49662834228)

## Executive summary

AgentWeather generates 24 consecutive hourly forecasts for Karachi. It covers US AQI, temperature, precipitation amount and rain probability, humidity, UV index, wind speed and direction. In the October test, Random Forest reduced average AQI RMSE by 38.9% relative to the previous day. Performance varied by output and lead. In a separate replay, the AQI forecast detected lower-level pollution well but underestimated a sustained peak.

The cloud run on 16 December demonstrated registry retrieval, forecasting, rule-based screening, a weather report, logging and publication. Feature-store synchronization and automated candidate training were paused in the last verified configuration. This report distinguishes a successful forecast from a complete retraining cycle. The dashboard is an experimental demonstration. It does not issue official warnings.

## 1. Data sources and preparation

| Input | Use | Limitation |
|---|---|---|
| Open-Meteo ERA5 | Historical weather and retrospective reference | Reanalysis can be revised and arrives later |
| Open-Meteo GFS Global | Recent experimental weather | Different distribution from ERA5 training inputs |
| Open-Meteo CAMS Global | AQI, particles and UV | Model estimates, with no independent station validation |
| OpenWeather | Separate current weather collection | Missing precipitation fields remain unknown |
| AQICN | Optional Karachi station context | Station 11790 must pass location, freshness and attribution checks |

The station check accepts readings up to two hours old. Missing credentials or stale readings leave CAMS as the available reference. The separate collection workflow and experimental forecast workflow have different input paths. Historical backfill uses dedicated scripts. Shared model features preserve the same input schema across training and prediction.

The pipeline aligns sources by UTC hour, rejects duplicate or discontinuous required timestamps and converts times to Karachi time for presentation. Temperature, humidity, wind speed, AQI, PM2.5 and PM10 may use the last original value for up to two hours. The donor must be in the input window. Imputed values cannot extend that limit. Replacement ages are recorded. Leading gaps remain empty. Rain, precipitation, snow, wind direction and UV are never forward-filled. Unresolved required gaps stop prediction. Training labels and evaluation references retain their original values.

## 2. Exploration, features and time split

Training summaries cover 6,552 hourly rows. Temperature ranged from 9.3 to 43.1 °C, humidity from 8 to 100%, wind speed from 0 to 10.91 m/s, AQI from 41 to 165 and UV from 0 to 11.7. Only 211 hours had positive precipitation. This sparsity makes a dry baseline important. PM2.5 and PM10 inform pollution forecasts. Circular wind components prevent a jump between 359° and 1°. The dashboard includes distributions, daily trends and hourly patterns.

The 147 model inputs include current values, lags of 1, 3, 6, 24, 48 and 168 hours, previous 3-, 6- and 24-hour means and standard deviations, and hourly changes. Cyclic terms encode local hour, weekday and annual season. Multi-horizon labels shift forward 1–24 hours. The newest 24 origins lack a complete target vector and stay out of supervised fitting. The first 168 hours supply context. Boundary exclusions keep training targets out of subsequent periods.

| Period | Purpose | Eligible forecast origins |
|---|---|---:|
| Nov 2025–Jul 2026 | Fit | 6,360 |
| Aug–Sep 2026 | Select models | 1,440 |
| Oct 2026 | Held-out test | 720 |

## 3. Model choice and evaluation

SARIMAX captures seasonal autocorrelation. Ridge provides a regularized linear comparison. Random Forest handles nonlinear interactions. LSTM learns sequential patterns. The validation criterion for continuous outputs was mean RMSE across leads. The baseline copies the value 24 hours before each target. Lower RMSE and MAE indicate smaller errors. R² compares squared error with a constant mean predictor. Negative values indicate worse performance than that mean.

The following tables use the archived October results. They cover selected models and the previous-day baseline. A complete matrix of every rejected candidate was unavailable in the deployment archive. Each first-table score is an arithmetic mean of 24 lead-specific values. Mean R² differs from pooled R².

### Mean across leads 1–24

| Output | Method | RMSE | MAE | R² |
|---|---|---:|---:|---:|
| US AQI | Random Forest | 9.1117 | 5.9871 | 0.7660 |
| US AQI | Previous day | 14.9094 | 11.0621 | 0.4105 |
| Temperature (°C) | SARIMAX | 1.0366 | 0.7528 | 0.9163 |
| Temperature (°C) | Previous day | 1.0226 | 0.7385 | 0.9195 |
| Humidity (percentage points) | LSTM | 10.9751 | 8.2433 | 0.7797 |
| Humidity (percentage points) | Previous day | 10.4268 | 7.5109 | 0.8053 |
| Precipitation (mm) | LSTM | 0.0113 | 0.0056 | -0.1608 |
| Precipitation (mm) | Previous day | 0.0149 | 0.0022 | -1.0225 |
| UV Index | Random Forest | 0.4249 | 0.2086 | 0.9665 |
| UV Index | Previous day | 0.3980 | 0.1286 | 0.9711 |
| Wind speed (m/s) | LSTM | 1.2241 | 0.9605 | 0.5232 |
| Wind speed (m/s) | Previous day | 1.2934 | 0.9882 | 0.4824 |

### Exactly 24 hours after cutoff

| Output | Method | RMSE | MAE | R² |
|---|---|---:|---:|---:|
| US AQI | Random Forest | 13.4364 | 9.5472 | 0.5312 |
| US AQI | Previous day | 14.9271 | 11.0514 | 0.4214 |
| Temperature (°C) | SARIMAX | 1.0971 | 0.8084 | 0.9091 |
| Temperature (°C) | Previous day | 1.0321 | 0.7492 | 0.9196 |
| Humidity (percentage points) | LSTM | 11.2669 | 8.4744 | 0.7737 |
| Humidity (percentage points) | Previous day | 10.5701 | 7.6417 | 0.8008 |
| Precipitation (mm) | LSTM | 0.0115 | 0.0057 | -0.1973 |
| Precipitation (mm) | Previous day | 0.0149 | 0.0022 | -1.0225 |
| UV Index | Random Forest | 0.4220 | 0.1817 | 0.9673 |
| UV Index | Previous day | 0.3962 | 0.1272 | 0.9712 |
| Wind speed (m/s) | LSTM | 1.4162 | 1.1267 | 0.3833 |
| Wind speed (m/s) | Previous day | 1.3034 | 0.9989 | 0.4777 |

Wind speed improved on average but lost at lead 24. Temperature, humidity and UV trailed the previous day on average. Precipitation improved RMSE against the previous day but lost on MAE, and the zero-precipitation baseline achieved lower RMSE (0.0105). The held-out scores were kept separate from tuning.

**Rain probability.** Random Forest achieved a mean Brier score of 0.01102, compared with 0.01111 for always dry and 0.02222 for previous day. The small difference and sparse rain limit conclusions about calibration. Hazard rules use hourly accumulation.

**Wind direction.** Ridge predicts sine and cosine. Mean angular MAE was 26.21° versus 28.32° for previous day. Angular RMSE was 43.79° versus 46.45°. These scores account for wraparound. Brier and angular errors supplement the six continuous-output comparisons.

**Explainability.** The SHAP panel explains historical Ridge examples, including the starting value, signed contributions and mean absolute contributions. For the displayed 24-hour temperature example, 26.0390 °C plus a combined −0.4493 °C gives 25.5897 °C. Contributions describe the fitted Ridge model. They cannot establish physical causality or explain every deployed model.

## 4. Agent workflow and forecast timing

The four LangGraph nodes share state. Input monitoring runs before forecasting. The forecast node uses the verified bundle, the alert node checks deterministic thresholds and the report node composes a brief. A separate evaluation workflow reviews model errors after later references arrive. The current graph reconstructs earlier ledger rows from published, verified files. The remote Feature Store is a separate synchronization target. Reports are generated per forecast. Daily and new-alert-only scheduling has not been demonstrated.

An issue at 03:27 PKT with a 02:00 cutoff needs intervals beginning at 04:00. The original first two leads are already in progress or past. The verified run combined 22 original predictions with two direct extensions, covering interval ends from 05:00 on 16 December through 04:00 on 17 December. Ridge predicts continuous variables and circular wind components. Logistic regression estimates rain. All 24 hours passed through the hazard rules. If fitting fails, the seven-day same-hour estimates are labeled and excluded from hazard checks. Original performance scores and the 576-row ledger retain cutoff leads 1–24. Extended predictions are saved in report metadata.

The alert agent checks AQI, heat, cold, humidity, precipitation, UV and wind speed, with guidance for the general public, sensitive groups and outdoor workers. Groq orders approved text. Code controls numbers and thresholds, with deterministic fallback. Report generation and actual delivery are separate. The run sent no public notifications.

## 5. Agent performance

### Alert replay

Across 43 forecasts issued 28 November–3 December PKT, the current rules were replayed on elapsed, prospective original intervals. Weather comparisons lacked 264 reference pairs. Missing values were excluded. CAMS and ERA5 are estimates. A forecast and target hour count once per condition, so consecutive runs may cover the same event.

| Threshold | Hits | False flags | Misses | Correct clears | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| AQI ≥101 | 772 | 4 | 1 | 169 | 99.5% | 99.9% |
| AQI ≥151 | 0 | 0 | 186 | 760 | Undefined | 0% |
| Humidity ≥85% | 0 | 0 | 4 | 678 | Undefined | 0% |
| Humidity ≥95% | 0 | 0 | 3 | 679 | Undefined | 0% |

Precision is undefined when there are no predicted positives. No positive review cases occurred for heat, cold, heavy precipitation, high UV or strong wind in the matched sample. Their recall remains unknown. The 186 higher-level AQI misses correspond to 21 consecutive target hours. Four high-humidity misses came from one forecast. The limited number of episodes constrains generalization.

The experimental AQI classifier uses AQI, PM2.5, PM10, recent changes and rolling averages. In a retrospective simulation with 60,468 overlapping pairs, it detected 947 positive pairs against 783 for persistence, with 579 versus 513 false flags. November alone contained 333 false flags. Inputs may have been revised and December peaks informed the design. Keep this model in shadow mode pending independent evidence. In the verified cloud run it saved 24 probabilities with no trigger at 10%.

### Drift and logging

Input screening compares 168 recent hours against 6,552 training hours. Review starts at an absolute mean shift of one training standard deviation or 5% outside the training range. The verified cloud run passed input checks. The separate 15 December error review flagged five outputs.

| Output | Error measure | Recent | Review reference |
|---|---|---:|---:|
| us aqi | RMSE | 6.676 | 5.479 |
| temperature c | RMSE | 2.023 | 0.868 |
| humidity pct | RMSE | 10.216 | 4.701 |
| wind speed ms | RMSE | 1.579 | 0.99 |
| wind direction deg | Angular MAE | 32.249 | 10.669 |

AQI mean horizon RMSE was 6.68 over 308 comparisons spanning 67 distinct target hours. An input screen can pass while model error rises. The drift decision logic checks eligibility, duplicate batches, freshness and cooldown. GitHub Issues #1 and #5 document review requests. Delivery to individual team members remains unverified.

All four agent nodes completed in [run 49662834228](https://github.com/abdulwakeel12/agentweather/actions/runs/49662834228). Groq took 367 ms for alert text and 485 ms for the report. Four call events represented two completed calls, with zero failures or unfinished calls. Three earlier artifacts recorded six additional successes. Eight successful calls are too few to establish reliability during service outages. The fallback test passed separately. A genuine failure-log read-back still requires evidence.

## 6. Engineering issues and outstanding work

| Issue | Response and status |
|---|---|
| Stale station data | Retain source attribution and use CAMS for the model series. |
| Archive gaps | Save forecast history between publication and evaluation. Prefer the evaluated version of the same run. |
| Local CSV line endings | Check the original hash, then allow CRLF normalization only when the normalized hash matches. |
| Missing future intervals | Direct extensions filled two endpoints in the verified run. Their accuracy needs separate evaluation. |
| Hopsworks materialization failure | Snapshot checks passed before a remote insert failed. The root cause requires Hopsworks job logs. Preserve the snapshot and inspect the stored tables before retrying. |
| Retraining and replacement | The scheduled candidate path trains Ridge. Its review gate covers AQI and wind speed and requires at least 5% lower RMSE than both incumbent and baseline plus no worse MAE than the incumbent. Review eligibility leaves the active bundle unchanged. |

The registry supplied 14 verified files from bundle version 1. The local forecast validator counted 192 model and 384 baseline rows. Drift conversion produced 18 input records and eight model-error records. These are local checks. Remote storage, recurring ingestion of engineered features, shared state read from Hopsworks, daily and drift-triggered training, and controlled registry replacement still need implementation or live confirmation. The last recorded settings paused storage sync and retraining. The system should remain a research demonstration until those checks and broader accuracy testing are complete.

## Evidence and reproduction

- [Repository snapshot](https://github.com/abdulwakeel12/agentweather/tree/78c3c7a) and [dashboard](https://abdulwakeel12-agentweather-deploymentdashboard-vkwvrm.streamlit.app/).
- Historical tables use `deployment/demo_data/evaluation/final_test_20261121T112620710620/`. Training summaries use `deployment/demo_data/eda/training/summary.json`.
- Alert replay uses evaluation runs 47499336055, 48580073541 and 48590510387. Earlier Groq evidence comes from runs 49374166677, 49408325884 and 49561082853.
- The project contains the evaluation logic, test suite and documentation in `docs/`. Run `python -m unittest discover -s tests -t . -q` in the project environment. The last recorded local suite passed all 192 tests.
