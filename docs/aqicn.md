# Karachi AQI reference

Run `python check_air_quality.py --check-only` with a private `AQICN_API_TOKEN` in the environment or local .env. Keep credentials out of Git. The command needs the Open-Meteo CAMS response and skips CSV writes. A successful exit can mean fallback. Look for **AQICN check: fresh** to verify station use.

The hourly collection workflow accepts the same optional Actions secret. It checks station 11790 against a Karachi coordinate window of ±0.35° and accepts a finite nonnegative AQI with attribution and an offset-aware timestamp aged zero to two hours. These are project choices. Missing credentials, stale observations or failed station checks select the CAMS estimate when available. If both AQI values are unusable, check-only fails.

The local console shows the selected reference and source. GitHub Actions logs the station check outcome only for AQICN. The saved CSV, Hopsworks schema and experimental forecast inputs continue to use CAMS. The station check does not run in the separate experimental forecast workflow. It provides context only and does not validate predictions.

[World Air Quality Index Project API and usage conditions](https://aqicn.org/api/). Keep station readings transient and credit the originating agency. Review public-use requirements before displaying readings on a public dashboard.
