"""Compatibility entry point for src.agentweather.monitoring.notify_drift."""
from src.agentweather.monitoring.notify_drift import (
    prepare as prepare,
    publish as publish,
    main,
)

if __name__ == "__main__":
    main()
