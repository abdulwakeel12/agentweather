"""Read aggregate counts only. No remote requests or model loading."""
import hashlib
import json
from pathlib import Path

import pandas as pd


def records(base):
    seed = base / "alert_history.json"
    candidates = json.loads(seed.read_bytes()) if seed.exists() else []
    archives = base / "evaluated_runs"
    for path in archives.glob("*/evaluations/*/alert_quality.json"):
        folder = path.parents[2]
        manifest = json.loads((folder / "publication.json").read_bytes())
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest["files"][path.relative_to(folder).as_posix()]:
            raise ValueError("Alert evaluation checksum mismatch")
        row = json.loads(data)
        if row["run_id"] != folder.name:
            raise ValueError("Unexpected alert evaluation run")
        candidates.append(row)
    selected = {}
    for item in candidates:
        rid = item["run_id"]
        if Path(rid).name != rid or rid in ("", ".", "..") or item["version"] != 1:
            raise ValueError("Unexpected record")
        prev = selected.get(rid)
        if prev is None or pd.Timestamp(prev["checked"]) < pd.Timestamp(item["checked"]):
            selected[rid] = item
    for rid, item in selected.items():
        raw = (archives / rid / "forecast.csv").read_bytes()
        if (hashlib.sha256(raw).hexdigest() != item["forecast_sha256"]
                and hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
                != item["forecast_sha256"]):
            raise ValueError("Forecast checksum mismatch")
    return list(selected.values())


def scores(items, level):
    rows = [r for x in items for r in x["rows"] if r["level"] == level]
    counts = ["hits", "false_flags", "misses", "clear", "missing"]
    table = pd.DataFrame(rows).groupby(["condition", "rule"], sort=False)[counts].sum().reset_index()
    def ratio(a, b):
        return f"{a/b:.1%}" if b else "—"
    table["Precision"] = [ratio(h, h+f) for h, f in zip(table.hits, table.false_flags)]
    table["Recall"] = [ratio(h, h+m) for h, m in zip(table.hits, table.misses)]
    table.columns = ["Condition", "Threshold", "Hits", "False flags", "Misses",
                     "Correct clears", "Missing", "Precision", "Recall"]
    return table


def show(st, base):
    st.subheader("Alert quality")
    st.caption("Replay of project thresholds against ERA5 weather and CAMS estimates. "
               "Results cover all included runs and are independent of the sidebar forecast.")
    try:
        items = records(base)
    except (OSError, ValueError, KeyError, TypeError):
        st.warning("Saved evaluation data could not be verified.")
        return
    if not items:
        st.info("Awaiting hourly comparisons.")
        return
    times = pd.to_datetime([x["issued"] for x in items], utc=True, format="mixed").tz_convert("Asia/Karachi")
    st.write(f"**{len(items)} forecasts** · Issued {times.min():%d %b %Y} to {times.max():%d %b %Y} PKT")
    level = st.radio("Threshold level", ["Review", "Elevated"], horizontal=True)
    data = scores(items, level)
    for r in data.itertuples():
        if r.Misses and not r.Hits:
            st.warning(f"{r.Condition} · {r.Threshold} · All {r.Misses} positive reference pairs were missed.")
    st.dataframe(data, hide_index=True, width="stretch")
    st.caption("Each forecast and target hour counts once per condition. Overlapping runs can cover "
               "the same hour. Only elapsed intervals starting at or after issuance are eligible. "
               "Missing references are excluded. Extended hours beyond the original 24 leads are excluded.")
    st.markdown("**Precision** measures how often a flag matched the reference. "
                "**Recall** measures how often the forecast caught a reference crossing. "
                "A dash means the denominator was zero.")
    st.caption("Review includes elevated crossings. The two levels overlap. These results measure "
               "replayed rules against modelled references. They cannot establish delivery or station accuracy.")
    st.download_button("Download alert results", data.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"alert_quality_{level.lower()}.csv", mime="text/csv")
