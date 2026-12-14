# Script inventory

Static scan of tracked Python imports, filename mentions, workflow test names and documentation. Mentions may be examples. Dynamic commands, remote settings and external callers require separate review. An empty row does not establish that a file is unused.

## Workflow entry points

| Workflow | Direct references |
|---|---|
| `.github/workflows/collect_data.yml` | `prepare_data.py`, `run_pipeline.py`, `tests/test_air_quality_append.py`, `tests/test_impute_inputs.py`, `tests/test_station_reference.py`, `upload_air_quality.py`, `upload_weather.py`, `validate_data.py` |
| `.github/workflows/daily_candidate_training.yml` | `run_daily_retraining.py` |
| `.github/workflows/evaluate_experimental_forecasts.yml` | `evaluate_saved_cloud_runs.py` |
| `.github/workflows/review_aqi_drift.yml` | `check_aqi_drift.py`, `review_metric_errors.py`, `review_wind_direction.py` |
| `.github/workflows/save_drift_events.yml` | `drift_decision.py`, `drift_log.py`, `notify_drift.py`, `tests/test_notify_drift.py` |
| `.github/workflows/save_forecast_checkpoint.yml` | None detected |
| `.github/workflows/sync_agent_logs.yml` | `sync_agent_logs.py`, `tests/test_agent_logging.py` |
| `.github/workflows/sync_forecast_ledger.yml` | `forecast_ledger.py`, `tests/test_forecast_ledger.py` |
| `.github/workflows/test_experimental_forecast.yml` | `publish_dashboard_results.py`, `run_experimental_pipeline.py`, `tests/test_forecast_ledger.py`, `tests/test_groq_agents.py`, `tests/test_hazard_rules.py`, `tests/test_impute_inputs.py`, `tests/test_ledger_context.py`, `tests/test_wind_display.py`, `verify_forecast_bundle.py` |

## Python files

| File | Referenced by |
|---|---|
| `agent_workflow.py` | `README.md` |
| `src/agentweather/pipelines/agent_workflow.py` | `agent_workflow.py` |
| `alert_agent.py` | `README.md`, `src/agentweather/pipelines/agent_workflow.py` |
| `src/agentweather/data/backfill_air_quality.py` | `backfill_history.py`, `tests/test_collection_paths.py` |
| `backfill_history.py` | `tests/test_collection_paths.py` |
| `backfill_retraining_references.py` | `src/agentweather/pipelines/run_daily_retraining.py` |
| `src/agentweather/data/backfill_weather.py` | `backfill_history.py`, `tests/test_collection_paths.py` |
| `src/agentweather/features/build_annual_dataset.py` | `tests/test_feature_package.py` |
| `build_features.py` | `README.md`, `src/agentweather/pipelines/agent_workflow.py`, `check_ridge_promotion.py`, `compare_snapshot_models.py`, `forecast.py`, `prepare_retraining_snapshot.py`, `src/agentweather/pipelines/run_experimental_pipeline.py`, `tests/test_impute_inputs.py` |
| `src/agentweather/features/build_historical_dataset.py` | `backfill_history.py`, `src/agentweather/features/build_annual_dataset.py`, `tests/test_feature_package.py` |
| `build_hourly_dataset.py` | `src/agentweather/pipelines/run_pipeline.py`, `tests/test_feature_package.py` |
| `src/agentweather/features/build_hourly_dataset.py` | `README.md`, `build_hourly_dataset.py`, `tests/test_impute_inputs.py`, `tests/test_feature_package.py` |
| `src/agentweather/features/build_targets.py` | `README.md`, `tests/test_feature_package.py` |
| `check_air_quality.py` | `src/agentweather/features/build_hourly_dataset.py`, `docs/aqicn.md`, `src/agentweather/pipelines/run_pipeline.py`, `tests/test_collection_paths.py` |
| `check_aqi_drift.py` | `.github/workflows/review_aqi_drift.yml` |
| `scripts/diagnostics/check_hourly_patterns.py` | None detected |
| `check_ridge_promotion.py` | None detected |
| `collect_recent_inputs.py` | `README.md`, `src/agentweather/pipelines/run_experimental_pipeline.py`, `tests/test_impute_inputs.py` |
| `src/agentweather/models/compare_models.py` | None detected |
| `scripts/diagnostics/compare_recent_sources.py` | None detected |
| `compare_snapshot_models.py` | `check_ridge_promotion.py` |
| `connect_hopsworks.py` | None detected |
| `dashboard.py` | `README.md` |
| `deployment/dashboard.py` | `README.md`, `deployment/README.md` |
| `deployment/report_agent.py` | `deployment/dashboard.py` |
| `deployment/wind_display.py` | `deployment/dashboard.py`, `src/agentweather/agents/experimental_agents.py`, `tests/test_wind_display.py` |
| `drift_agent.py` | `README.md` |
| `src/agentweather/monitoring/drift_agent.py` | `drift_agent.py`, `src/agentweather/pipelines/agent_workflow.py`, `src/agentweather/agents/experimental_agents.py` |
| `drift_decision.py` | `.github/workflows/save_drift_events.yml` |
| `src/agentweather/monitoring/drift_decision.py` | `drift_decision.py`, `tests/test_drift_decision.py` |
| `drift_log.py` | `.github/workflows/save_drift_events.yml` |
| `src/agentweather/monitoring/drift_log.py` | `drift_log.py`, `src/agentweather/monitoring/drift_decision.py`, `src/agentweather/monitoring/manual_drift_sync.py`, `tests/test_drift_decision.py`, `tests/test_manual_drift_sync.py` |
| `eda_training.py` | None detected |
| `evaluate_baseline.py` | `evaluate_final_test.py`, `prepare_retraining_snapshot.py`, `src/agentweather/models/train_lstm.py`, `train_models.py`, `train_statistical.py` |
| `evaluate_experimental.py` | `README.md`, `evaluate_saved_cloud_runs.py`, `src/agentweather/pipelines/run_experimental_pipeline.py` |
| `evaluate_final_test.py` | `README.md` |
| `evaluate_saved_cloud_runs.py` | `.github/workflows/evaluate_experimental_forecasts.yml` |
| `src/agentweather/agents/experimental_agents.py` | `src/agentweather/pipelines/run_experimental_pipeline.py`, `tests/test_groq_agents.py`, `tests/test_ledger_context.py` |
| `export_ridge_shap.py` | None detected |
| `forecast.py` | `README.md`, `src/agentweather/pipelines/agent_workflow.py`, `check_ridge_promotion.py`, `compare_snapshot_models.py`, `src/agentweather/pipelines/run_experimental_pipeline.py`, `verify_registry_forecasts.py` |
| `forecast_ledger.py` | `.github/workflows/sync_forecast_ledger.yml` |
| `src/agentweather/storage/forecast_ledger.py` | `forecast_ledger.py`, `src/agentweather/agents/ledger_context.py`, `tests/test_forecast_ledger.py` |
| `src/agentweather/agents/groq_editor.py` | `src/agentweather/agents/experimental_agents.py`, `tests/test_agent_logging.py`, `tests/test_groq_agents.py` |
| `src/agentweather/agents/hazard_rules.py` | `src/agentweather/agents/experimental_agents.py`, `tests/test_hazard_rules.py` |
| `hopsworks_training_data.py` | `train_models.py` |
| `src/agentweather/features/impute_inputs.py` | `src/agentweather/features/build_hourly_dataset.py`, `collect_recent_inputs.py`, `tests/test_impute_inputs.py`, `tests/test_feature_package.py` |
| `scripts/diagnostics/inspect_hopsworks_history.py` | None detected |
| `src/agentweather/agents/ledger_context.py` | `src/agentweather/agents/experimental_agents.py`, `tests/test_ledger_context.py` |
| `main.py` | `src/agentweather/features/build_hourly_dataset.py`, `src/agentweather/pipelines/run_pipeline.py`, `tests/test_collection_paths.py` |
| `manual_drift_sync.py` | Manual CLI |
| `src/agentweather/monitoring/manual_drift_sync.py` | `manual_drift_sync.py`, `tests/test_manual_drift_sync.py` |
| `notify_drift.py` | `.github/workflows/save_drift_events.yml` |
| `src/agentweather/monitoring/notify_drift.py` | `notify_drift.py`, `tests/test_notify_drift.py` |
| `prepare_data.py` | `.github/workflows/collect_data.yml`, `src/agentweather/storage/upload_air_quality.py`, `src/agentweather/storage/upload_weather.py`, `verify_weather.py` |
| `prepare_retraining_snapshot.py` | `src/agentweather/pipelines/run_daily_retraining.py` |
| `publish_dashboard_results.py` | `.github/workflows/test_experimental_forecast.yml`, `evaluate_saved_cloud_runs.py` |
| `register_forecast_bundle.py` | None detected |
| `register_ridge_candidate.py` | None detected |
| `report_agent.py` | `README.md`, `src/agentweather/pipelines/agent_workflow.py`, `dashboard.py` |
| `review_metric_errors.py` | `.github/workflows/review_aqi_drift.yml` |
| `review_wind_direction.py` | `.github/workflows/review_aqi_drift.yml` |
| `run_daily_retraining.py` | `.github/workflows/daily_candidate_training.yml` |
| `src/agentweather/pipelines/run_daily_retraining.py` | `run_daily_retraining.py` |
| `run_experimental_pipeline.py` | `.github/workflows/test_experimental_forecast.yml`, `README.md`, `dashboard.py`, `deployment/dashboard.py` |
| `src/agentweather/pipelines/run_experimental_pipeline.py` | `run_experimental_pipeline.py` |
| `run_pipeline.py` | `.github/workflows/collect_data.yml`, `README.md`, `validate_data.py` |
| `src/agentweather/pipelines/run_pipeline.py` | `run_pipeline.py` |
| `src/agentweather/features/split_historical_data.py` | `tests/test_feature_package.py` |
| `src/agentweather/data/station_reference.py` | `src/agentweather/data/air_quality.py`, `tests/test_station_reference.py` |
| `sync_agent_logs.py` | `.github/workflows/sync_agent_logs.yml` |
| `src/agentweather/storage/sync_agent_logs.py` | `sync_agent_logs.py`, `tests/test_agent_logging.py` |
| `sync_retraining_snapshot.py` | `check_ridge_promotion.py`, `compare_snapshot_models.py`, `src/agentweather/monitoring/drift_log.py`, `src/agentweather/storage/forecast_ledger.py`, `src/agentweather/pipelines/run_daily_retraining.py`, `src/agentweather/storage/sync_agent_logs.py`, `train_snapshot_ridge.py` |
| `sync_training_hopsworks.py` | None detected |
| `tests/test_agent_logging.py` | `.github/workflows/sync_agent_logs.yml` |
| `tests/test_air_quality_append.py` | `.github/workflows/collect_data.yml` |
| `tests/test_drift_decision.py` | None detected |
| `tests/test_forecast_ledger.py` | `.github/workflows/sync_forecast_ledger.yml`, `.github/workflows/test_experimental_forecast.yml`, `tests/test_ledger_context.py` |
| `tests/test_groq_agents.py` | `.github/workflows/test_experimental_forecast.yml` |
| `tests/test_hazard_rules.py` | `.github/workflows/test_experimental_forecast.yml` |
| `tests/test_feature_package.py` | unittest discovery |
| `tests/test_impute_inputs.py` | `.github/workflows/collect_data.yml`, `.github/workflows/test_experimental_forecast.yml` |
| `tests/test_ledger_context.py` | `.github/workflows/test_experimental_forecast.yml` |
| `tests/test_manual_drift_sync.py` | None detected |
| `tests/test_notify_drift.py` | `.github/workflows/save_drift_events.yml` |
| `tests/test_station_reference.py` | `.github/workflows/collect_data.yml` |
| `tests/test_wind_display.py` | `.github/workflows/test_experimental_forecast.yml` |
| `src/agentweather/models/train_lstm.py` | `README.md` |
| `train_models.py` | `README.md`, `check_ridge_promotion.py`, `compare_snapshot_models.py`, `train_snapshot_ridge.py` |
| `src/agentweather/models/train_rain_probability.py` | `README.md` |
| `train_snapshot_ridge.py` | `src/agentweather/pipelines/run_daily_retraining.py` |
| `train_statistical.py` | `README.md`, `evaluate_final_test.py`, `src/agentweather/models/train_lstm.py`, `src/agentweather/models/train_rain_probability.py`, `src/agentweather/models/train_wind_direction.py`, `verify_registry_forecasts.py`, `verify_saved_models.py` |
| `src/agentweather/models/train_wind_direction.py` | `README.md` |
| `upload_air_quality.py` | `.github/workflows/collect_data.yml`, `README.md` |
| `src/agentweather/storage/upload_air_quality.py` | `upload_air_quality.py`, `tests/test_air_quality_append.py`, `verify_air_quality.py` |
| `upload_weather.py` | `.github/workflows/collect_data.yml`, `README.md` |
| `src/agentweather/storage/upload_weather.py` | `upload_weather.py`, `verify_weather.py` |
| `validate_data.py` | `.github/workflows/collect_data.yml` |
| `verify_air_quality.py` | `src/agentweather/storage/upload_air_quality.py` |
| `verify_forecast_bundle.py` | `.github/workflows/test_experimental_forecast.yml` |
| `verify_registry_candidate.py` | None detected |
| `verify_registry_forecasts.py` | None detected |
| `verify_saved_models.py` | `verify_registry_forecasts.py` |
| `verify_weather.py` | None detected |
| `scripts/diagnostics/verify_weather_source.py` | None detected |
| `src/agentweather/data/weather.py` | `main.py`, `tests/test_collection_paths.py` |
| `src/agentweather/data/air_quality.py` | `check_air_quality.py`, `tests/test_collection_paths.py`, `tests/test_station_reference.py` |
| `src/agentweather/data/paths.py` | Weather, air quality and historical collection modules |
| `tests/test_collection_paths.py` | unittest discovery |

### Collection entry points

Run commands from the checkout root. The hourly pipeline still invokes `main.py` and `check_air_quality.py`. The monthly driver remains `backfill_history.py`. For individual historical clients use `python -m src.agentweather.data.backfill_weather` or `python -m src.agentweather.data.backfill_air_quality`. These commands may fetch data and write local files. Check the selected dates first.
