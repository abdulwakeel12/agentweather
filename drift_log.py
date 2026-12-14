"""Compatibility entry point for src.agentweather.monitoring.drift_log."""
from src.agentweather.monitoring.drift_log import (
    GROUP as GROUP,
    NUM as NUM,
    TEXT as TEXT,
    canonical as canonical,
    digest as digest,
    events as events,
    store as store,
    upload as upload,
    main,
)

if __name__ == "__main__":
    main()
