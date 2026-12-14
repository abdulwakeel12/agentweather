"""Compatibility entry point for src.agentweather.storage.upload_weather."""
from src.agentweather.storage.upload_weather import (
    BOOLEAN_COLUMNS as BOOLEAN_COLUMNS,
    NUMERIC_COLUMNS as NUMERIC_COLUMNS,
    TIMESTAMP_COLUMNS as TIMESTAMP_COLUMNS,
    main as main,
    make_record_id as make_record_id,
)

if __name__ == "__main__":
    main()
