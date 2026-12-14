"""Compatibility entry point for src.agentweather.storage.sync_agent_logs."""
from src.agentweather.storage.sync_agent_logs import (
    COLUMNS as COLUMNS,
    DESCRIPTION as DESCRIPTION,
    GROUPS as GROUPS,
    STRINGS as STRINGS,
    canonical as canonical,
    load_events as load_events,
    main as main,
    sha as sha,
    stamp as stamp,
    sync as sync,
    verify as verify,
)

if __name__ == "__main__":
    main()
