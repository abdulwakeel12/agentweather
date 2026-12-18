# AgentWeather • Karachi

[Open the 24-hour forecast](https://abdulwakeel12-agentweather-deploymentdashboard-vkwvrm.streamlit.app/) · [Technical report](docs/technical_report.md) · [Model validation](docs/model_validation_audit.md) · [System guide](docs/system_guide.md)

AgentWeather forecasts US AQI, temperature, hourly precipitation and rain probability, humidity, UV index, and wind speed and direction. It combines statistical, machine learning and neural models with a LangGraph workflow that reviews inputs, forecasts conditions, checks hazards and writes a weather bulletin.

**Status on 19 December 2026.** GitHub Actions published experimental forecasts in ten consecutive hourly runs. The separate OpenWeather collection workflow is paused following the cloud compute freeze. End-to-end storage and automated model replacement remain unverified. Treat these forecasts as research outputs.

## Explore the dashboard

Select **Experimental recent inputs** and check the issue time in Karachi. Refresh reloads saved results. Weather Overview shows the next 24 intervals. Alerts and Report provides guidance for the public, sensitive groups and outdoor workers. Agent Activity shows logged outcomes and failures. Model Performance covers evaluation and drift. SHAP Explanations uses historical Ridge examples. Historical Analysis shows distributions and time patterns.

## How a forecast is produced

1. Historical training uses ERA5 and CAMS. Recent inputs use GFS and CAMS. AQICN station data must pass location and freshness checks. The separate observation pipeline collects OpenWeather data.
2. UTC alignment, limited gap filling, lags and rolling features prepare inputs. Chronological splits keep training labels outside validation. Forecasts cover leads 1–24, with direct extensions when the issue time requires later endpoints.
3. Model comparisons use the previous day as a baseline. Rain probability uses Brier scores and wind direction uses circular errors. The forecast ledger records predictions and carries verified context between runs.
4. Fixed rules determine alerts. Groq assists with wording, with a deterministic fallback. Monitoring checks input shifts and subsequent forecast errors.

## Reproduce the offline comparison

With Python 3.12 in a fresh Linux environment, install the comparison dependencies and run the following from the repository root. Use a new output directory each time.

```sh
python -m pip install -r docs/offline_review/requirements.txt
python -m unittest -v tests.test_compare_families
python compare_families.py docs/offline_review/history.csv offline-run-01
```

Append `--families Ridge` for a quick run. Training uses saved records and requires no API keys. Keep generated models outside commits. See [mean validation scores](docs/offline_review/summary.csv), [all 576 scores](docs/offline_review/scores.csv), [run metadata](docs/offline_review/run.json) and [extension validation](docs/extension_validation/method.md).

The optional **Compare forecast models offline** action uses the archived CSV on manual dispatch. Automatic comparison requires the repository variable `ENABLE_FAMILY_COMPARISON` set to `true` and a successful upstream run with a new daily candidate artifact. It only publishes evaluation files. Existing scheduling and deployment settings stay independent.

## Run the dashboard

In the project's full environment, run `python -m streamlit run deployment/dashboard.py`. See [contributor setup](CONTRIBUTING.md), [script inventory](docs/script_inventory.md) and [cloud verification steps](docs/cloud_checks.md). Keep credentials in environment variables or repository secrets.

Data sources include [Open-Meteo](https://open-meteo.com/), [ERA5](https://cds.climate.copernicus.eu/), [CAMS](https://atmosphere.copernicus.eu/), [OpenWeather](https://openweathermap.org/) and [AQICN](https://aqicn.org/). Reanalysis and model estimates retain their source labels.
