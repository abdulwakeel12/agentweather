"""Compatibility entry point for src.agentweather.storage.forecast_ledger."""
from src.agentweather.storage.forecast_ledger import (
    COLUMNS as COLUMNS,
    DESCRIPTION as DESCRIPTION,
    GROUP as GROUP,
    METRICS as METRICS,
    STRING_COLUMNS as STRING_COLUMNS,
    VERSION as VERSION,
    build_ledger as build_ledger,
    canonical as canonical,
    digest as digest,
    main as main,
    sync_ledger as sync_ledger,
    utc as utc,
    verify_rows as verify_rows,
)

if __name__ == "__main__":
    main()
