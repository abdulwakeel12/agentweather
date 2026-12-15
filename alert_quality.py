"""Replay the current experimental rules on eligible original horizons."""
import hashlib
import io
import json

import numpy as np
import pandas as pd

from src.agentweather.agents.hazard_rules import RULES


def summarize(run_id, forecast, reference, metadata):
    digest = hashlib.sha256(forecast).hexdigest()
    if digest != metadata["input_hashes"]["forecast.csv"]:
        raise ValueError("Wrong forecast for this evaluation")
    def hourly(data):
        table = pd.read_csv(io.BytesIO(data))
        table.index = pd.to_datetime(table.pop("valid_time_utc"), utc=True)
        if table.index.hasnans or not table.index.is_unique:
            raise ValueError("Duplicate or absent forecast time")
        return table
    f, r = hourly(forecast), hourly(reference)
    issued = pd.Timestamp(metadata["forecast_generated_at_utc"])
    cutoff = pd.Timestamp(metadata["input_cutoff_utc"])
    checked = pd.Timestamp(metadata["checked_at_utc"])
    hour = pd.Timedelta(hours=1)
    if (not cutoff <= issued <= checked or not pd.to_datetime(f.generated_at_utc, utc=True, format="mixed").eq(issued).all()
            or not f.index.equals(pd.date_range(cutoff + hour, periods=24, freq="h"))
            or not f.horizon_hours.eq(range(1, 25)).all()):
        raise ValueError("Inconsistent forecast window")
    f = f[(f.index - hour >= issued) & (f.index <= checked)]
    r = r.reindex(f.index)
    rows = []
    for key, name, unit, first, second, _ in RULES:
        a, b = f[key].to_numpy(float), r[key].to_numpy(float)
        if not np.isfinite(a).all():
            raise ValueError("Nonfinite forecast")
        ok = np.isfinite(b)
        for level, limit in (("Review", first), ("Elevated", second)):
            test = np.less_equal if second < first else np.greater_equal
            p, y = test(a[ok], limit), test(b[ok], limit)
            rows.append(dict(condition=name, level=level,
                             rule=f"{'≤' if second < first else '≥'} {limit} {unit}",
                             hits=int((p & y).sum()), false_flags=int((p & ~y).sum()),
                             misses=int((~p & y).sum()), clear=int((~p & ~y).sum()),
                             missing=int((~ok).sum())))
    return dict(version=1, run_id=run_id, forecast_sha256=digest, issued=issued.isoformat(),
                checked=checked.isoformat(), rows=rows)


def publish(folder, run_dir, target):
    if not (folder / "reference_values.csv").exists():
        return
    result = summarize(run_dir.name, (run_dir / "forecast.csv").read_bytes(),
                       (folder / "reference_values.csv").read_bytes(),
                       json.loads((folder / "evaluation_metadata.json").read_bytes()))
    (target / "alert_quality.json").write_text(json.dumps(result), encoding="utf-8")
