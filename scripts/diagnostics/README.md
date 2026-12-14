# Standalone diagnostics

Run from the repository root in the pipeline environment. These checks are optional. The scripts resolve data and credentials relative to the repository root.

| Script | Prerequisites and behavior |
|---|---|
| `check_hourly_patterns.py` | Inspect local training and historical files. |
| `compare_recent_sources.py` | Compare a specific November 2026 snapshot with an external archive. Check SNAPSHOT_PATH before use. Writes local comparison files. |
| `verify_weather_source.py` | Compare a November 2025 sample against an external source. Requires the historical CSV and writes local diagnostic output. |
| `inspect_hopsworks_history.py` | Inspect remote history using configured Hopsworks credentials. Requires remote access. |

Example with the local training data available

```powershell
python scripts/diagnostics/check_hourly_patterns.py
```
