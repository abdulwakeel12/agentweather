"""Compatibility entry point for src.agentweather.monitoring.drift_agent."""
from src.agentweather.monitoring.drift_agent import (
    assess_drift as assess_drift,
    main,
)

if __name__ == "__main__":
    raise SystemExit(main())
