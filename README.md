# AgentWeather · Karachi

[Watch the 90-second demo](docs/AgentWeather_Demo.mp4) · [Open the dashboard](https://abdulwakeel12-agentweather-deploymentdashboard-vkwvrm.streamlit.app/) · [Read the report](docs/AgentWeather_Report.pdf) · [Project requirements](Project%20Overview.pdf)

AgentWeather produces a 24-hour outlook for Karachi. It forecasts US AQI, temperature, humidity, precipitation, rain probability, UV index, wind speed and direction. A LangGraph workflow checks inputs, runs the forecast, applies alert rules and prepares a bulletin.

**Research demonstration · 2 January 2027.** Check the issue time before reading a forecast. The system missed severe AQI peaks in historical replay. Use official sources for safety decisions.

## Explore a forecast

1. Select **Experimental recent inputs**. Check the issue time in Karachi and the source labels.
2. Open **Weather Overview** to inspect the next 24 intervals. Refresh reloads published files.
3. Open **Alerts and Report** to see when a threshold was crossed. Compare the bulletin with **Agent Activity**.
4. Inspect **Model Performance** for errors and drift. **SHAP Explanations** uses historical Ridge examples.

In the [saved example](https://github.com/abdulwakeel12/agentweather/actions/runs/53187550130), AQI reached 101.6 at 23:00 PKT on 2 January. That crossed the review threshold of 101 for one hour. The underlying AQI reference was a model estimate.

## Run the dashboard locally

From PowerShell with Python 3.11 installed, use an isolated environment.

```powershell
git clone https://github.com/abdulwakeel12/agentweather.git
Set-Location agentweather
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r deployment/requirements.txt
.\.venv\Scripts\python.exe -m streamlit run deployment/dashboard.py
```

Open the local URL printed by Streamlit. Start with the saved dashboard data. If the app is sleeping or a provider is unavailable, the video and PDF document a completed run.

## How the system works

| Stage | What happens |
|---|---|
| Data | Historical ERA5 weather and CAMS air estimates provide reference data. Recent runs use GFS and CAMS. Station readings must pass freshness and location checks. OpenWeather observations have a separate collection path. |
| Features | Align timestamps in UTC, limit gap filling, derive lagged and rolling features, and keep training labels outside validation. |
| Forecast | Compare models by output and lead. Preserve original forecasts separately from baseline and display values. |
| Agents | Fixed rules determine alerts. Groq can assist with wording. A template handles failures. Daily, new and escalated conditions trigger bulletin review. |
| Monitoring | Track changes in inputs and later forecast errors. Review candidates before replacing a model. |

## Reproduce the offline comparison

Use a fresh Linux Python 3.12 environment from the repository root. No API keys are required for the saved-data comparison. Choose a new output directory for every run.

```bash
python3.12 -m venv .venv-review
source .venv-review/bin/activate
python -m pip install -r docs/offline_review/requirements.txt
python -m unittest -v tests.test_compare_families
python compare_families.py docs/offline_review/history.csv offline-run-01 --families Ridge
```

Omit `--families Ridge` for Ridge, SARIMAX and LSTM alongside the previous-day baseline. Compare [mean scores](docs/offline_review/summary.csv) and [576 lead-level scores](docs/offline_review/scores.csv). These November–December results are separate from the October holdout.

On the October holdout, AQI RMSE was 9.11 versus 14.91 for yesterday. Yesterday performed better on temperature, humidity and UV. See the [validation audit](docs/model_validation_audit.md) and [extension evaluation](docs/extension_validation/method.md).

## Development and verification

Use the [contributor setup](CONTRIBUTING.md) for the full project environment. Run these checks from the repository root.

```powershell
python -m unittest discover -s tests -t . -q
python scripts/check_internship.py --offline
```

The recorded submission checks passed 240 tests and verified 437 alert summaries with zero rejections. The summary audit excludes the initial 43 forecasts.

For local collection, configure the required provider credentials using `.env.example` as a guide. Keep secrets out of Git. The following commands contact providers during collection and validate the resulting local files.

```powershell
python run_pipeline.py
python validate_data.py
python prepare_data.py
```

## Cloud status

Manual Hopsworks writes and read-back checks succeeded for weather, air quality, hourly features, forecast ledger, agent logs and drift events. Scheduled cloud writes and retraining were paused to conserve quota. Automatic model replacement remains unverified. An hourly forecast dispatch is independent of the observation upload schedule.

See [cloud checks](docs/cloud_checks.md), [system guide](docs/system_guide.md), [technical report](docs/technical_report.md) and [script inventory](docs/script_inventory.md).

Data providers include [Open-Meteo](https://open-meteo.com/), [ERA5](https://cds.climate.copernicus.eu/), [CAMS](https://atmosphere.copernicus.eu/), [OpenWeather](https://openweathermap.org/) and [AQICN](https://aqicn.org/).

Wakeel Ahmed · 10Pearls SHINE Cohort 10 · Data Science
