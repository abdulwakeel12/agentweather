# How AgentWeather produces a forecast

## Two sources of hourly data

The collection workflow runs `run_pipeline.py` to collect OpenWeather observations and Open-Meteo CAMS estimates. The [AQICN check](aqicn.md) provides station context when fresh. It does not replace the CAMS training series. See the [missing input policy](../README.md#missing-input-policy) for eligible fields, gap limits and flags.

The experimental pipeline uses recent GFS and CAMS inputs with older ERA5 history. Ingestion and experimental forecasting have separate entry points. Check the forecast input cutoff before interpreting a published result.

## From inputs to the dashboard

1. `run_experimental_pipeline.py` checks the history and loads the selected forecasting models. Keep registry verification and recovery checkpoints available.
2. `src/agentweather/agents/experimental_agents.py` runs input monitoring, forecasting, alert policy and reporting as four LangGraph nodes. The forecast has 24 target hours. The alert policy evaluates six metric families. Groq may order approved sentences. Code supplies numbers and fallback text.
3. `src/agentweather/agents/ledger_context.py` verifies the previous publication and reconstructs ledger rows. It compares temperature and AQI for identical target times. A one-hour shift gives 23 matches. Equal or later prior cutoffs produce `not_earlier`. Changes between forecasts measure revisions, not accuracy.
4. `publish_dashboard_results.py` checks the saved files before publishing. Streamlit reads `deployment/cloud_data/`. Preserve file bytes and checksum checks. The root dashboard is a separate local entry point.

## Monitoring and storage

Input screening compares feature distributions. Later evaluations compare predictions with ERA5 and CAMS estimates when target hours have elapsed. Rain probability uses Brier score and wind direction uses angular MAE. Other reviewed outputs use RMSE. The review may cover earlier runs than the latest forecast.

| Destination | Writer | Verification |
|---|---|---|
| aw_forecast_ledger | forecast_ledger.py | Check run IDs and read back 576 rows for a complete run including baselines. |
| aw_agent_call_log | sync_agent_logs.py | Match event IDs and saved call outcomes. |
| aw_agent_failure_log | sync_agent_logs.py | Check a genuine failed call. An empty failure batch can skip group creation. |
| aw_drift_log | drift_log.py | Verify exact event IDs and values after a controlled upload. |

A GitHub artifact confirms local record generation only. The experimental graph reads the previous published files independently of remote ledger synchronization. Treat Hopsworks persistence as unverified until read-back succeeds. During a compute freeze keep automatic writes and training paused. A deferred decision does not indicate a completed training run. Never retry an uncertain upload before inspecting its remote state.
