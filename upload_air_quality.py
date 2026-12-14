"""Compatibility entry point for src.agentweather.storage.upload_air_quality."""
from src.agentweather.storage.upload_air_quality import (
    append_new_records as append_new_records,
    main as main,
    plan_append as plan_append,
    prepare_batch as prepare_batch,
    save_receipt as save_receipt,
)

if __name__ == "__main__":
    main()
