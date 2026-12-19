"""Display saved historical and experimental AgentWeather results."""

import json
import re
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from report_agent import read_forecast
from wind_display import bearing, wind_summary
from forecast_window import restore_window, label as window_label

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "demo_data"
TEST_DIR = DATA_DIR / "evaluation/final_test_20261121T112620710620"
EDA_DIR = DATA_DIR / "eda/training"
EXPERIMENT_DIR = DATA_DIR / "experimental_forecasts"
CLOUD_DIR = BASE_DIR / "cloud_data" / "experimental_forecasts"
HISTORY_DIR = BASE_DIR / "forecast_history"
EVALUATED_DIR = BASE_DIR / "evaluated_runs"

HISTORICAL_MODE = "retrospective_historical_demo"
EXPERIMENTAL_MODE = "experimental_mixed_source"

METRICS = {
    "Temperature": ("temperature_c", "Temperature (°C)"),
    "Humidity": ("humidity_pct", "Humidity (%)"),
    "Air quality": ("us_aqi", "Modelled US AQI"),
    "UV Index": ("uv_index", "UV Index"),
    "Wind speed": ("wind_speed_ms", "Wind speed (m/s)"),
    "Precipitation": ("precipitation_mm", "Hourly precipitation (mm)"),
    "Rain probability": (
        "rain_probability",
        "Hourly rain probability (%)",
    ),
}

MODEL_NAMES = {
    "selected_models": "Selected models",
    "random_forest": "Random Forest",
    "lstm": "LSTM",
    "sarimax": "SARIMAX",
    "ridge": "Ridge",
    "persistence": "Latest-value baseline",
    "previous_day": "Previous-day baseline",
    "zero_precipitation": "Zero-rainfall baseline",
    "training_mean_precipitation": "Training-average baseline",
    "always_dry": "Always-dry baseline",
    "training_frequency": "Training-frequency baseline",
    "logistic": "Logistic regression",
}

ERRORS = (OSError, ValueError, KeyError, TypeError)


def read_json(path):
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise TypeError(f"Expected a JSON object: {path.name}")
    return value


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def format_time(value):
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is None:
        raise ValueError("Timestamp must contain a timezone.")
    return timestamp.tz_convert("Asia/Karachi").strftime(
        "%d %b %Y, %H:%M PKT"
    )


def prepare_display(frame):
    frame = frame.copy()
    frame["valid_time_utc"] = pd.to_datetime(
        frame["valid_time_utc"], utc=True, errors="raise"
    )
    frame = frame.sort_values("valid_time_utc")
    frame["Time (PKT)"] = (
        frame["valid_time_utc"]
        .dt.tz_convert("Asia/Karachi")
        .dt.tz_localize(None)
    )
    return frame


def load_historical():
    for path in sorted(
        (DATA_DIR / "agent_logs").glob("*.json"), reverse=True
    ):
        try:
            log = read_json(path)
        except ERRORS:
            continue

        if (
            log.get("status") != "success"
            or log.get("mode") != HISTORICAL_MODE
            or not log.get("monitoring_path")
            or not log.get("report_path")
        ):
            continue

        run_id = log["run_id"]
        if (
            not isinstance(run_id, str)
            or not re.fullmatch(r"\d{8}T\d{12}_[a-f0-9]{8}", run_id)
            or path.stem != run_id
        ):
            raise ValueError("Invalid historical run identifier.")

        forecast_path = (
            DATA_DIR / "forecasts" / f"agent_forecast_{run_id}.csv"
        )
        rows, origin, forecast_run = read_forecast(forecast_path)

        if forecast_run != run_id:
            raise ValueError("Historical forecast and log do not match.")
        if pd.Timestamp(log["origin_utc"]) != pd.Timestamp(origin):
            raise ValueError("Historical origins do not match.")

        alerts = read_json(
            DATA_DIR / "alerts" / f"agent_alerts_{run_id}.json"
        )
        monitoring = read_json(
            DATA_DIR / "monitoring" / f"agent_monitoring_{run_id}.json"
        )
        for document in (alerts, monitoring):
            if (
                document.get("agent_run_id") != run_id
                or document.get("mode") != HISTORICAL_MODE
            ):
                raise ValueError("Historical outputs belong to different runs.")

        if pd.Timestamp(alerts["prediction_time_utc"]) != pd.Timestamp(origin):
            raise ValueError("Alert origin differs.")
        if pd.Timestamp(monitoring["window_end_utc"]) != pd.Timestamp(origin):
            raise ValueError("Monitoring origin differs.")

        report = (
            DATA_DIR / "reports" / f"agent_report_{run_id}.md"
        ).read_text(encoding="utf-8")
        if run_id not in report:
            raise ValueError("Historical report identifier differs.")

        return log, prepare_display(pd.DataFrame(rows)), alerts, monitoring, report

    raise FileNotFoundError("No completed historical workflow was found.")


def list_experimental_runs():
    # A scored copy supersedes the same archived run. Keep the live copy first.
    runs = {}
    for parent in (CLOUD_DIR, EVALUATED_DIR, HISTORY_DIR, EXPERIMENT_DIR):
        for path in parent.glob("*/execution_log.json"):
            folder = path.parent
            if folder.name in runs:
                continue
            try:
                log = read_json(path)
                stamp = pd.Timestamp(log["generated_at_utc"])
                if (log.get("status") == "success"
                        and log.get("mode") == EXPERIMENTAL_MODE
                        and log.get("run_id") == folder.name
                        and stamp.tzinfo is not None
                        and (folder / "forecast.csv").is_file()
                        and (folder / "baseline_predictions.csv").is_file()
                        and (parent == EXPERIMENT_DIR or
                             ((parent.parent if parent == CLOUD_DIR else folder)
                              / "publication.json").is_file())):
                    runs[folder.name] = (stamp, folder)
            except ERRORS:
                continue
    return [folder for _, folder in sorted(runs.values(), reverse=True)]


def forecast_label(path, latest_run):
    log = read_json(path / "execution_log.json")
    timestamp = pd.Timestamp(log["generated_at_utc"])
    if pd.isna(timestamp) or timestamp.tzinfo is None:
        raise ValueError("Forecast generation time must contain a timezone.")
    label = timestamp.tz_convert("Asia/Karachi").strftime(
        "%d %b %Y, %I:%M:%S %p PKT"
    )
    if path == latest_run and path.parent == CLOUD_DIR:
        label += " — Latest"
    if path.parent == HISTORY_DIR:
        label += " — Saved forecast"
    elif path.parent == EVALUATED_DIR:
        label += " — Evaluated archive"
    elif path.parent == EXPERIMENT_DIR:
        label += " — Demo archive"
    return label


def load_experimental(run_dir):
    if run_dir.parent in (EVALUATED_DIR, HISTORY_DIR):
        publication = read_json(run_dir / "publication.json")
        if publication["run_id"] != run_dir.name:
            raise ValueError("Evaluated publication run ID differs.")
        for name in ("forecast.csv", "baseline_predictions.csv", "execution_log.json"):
            if name not in publication["files"]:
                raise ValueError("Missing evaluated forecast checksum.")
        for name, digest in publication["files"].items():
            target = (run_dir / name).resolve()
            target.relative_to(run_dir.resolve())
            if file_hash(target) != digest:
                raise ValueError(f"Evaluated publication checksum mismatch: {name}")
    if run_dir.parent == CLOUD_DIR:
        publication = read_json(CLOUD_DIR.parent / "publication.json")
        if publication["run_id"] != run_dir.name:
            raise ValueError("Cloud publication run ID differs.")
        for name in ("forecast.csv", "baseline_predictions.csv", "execution_log.json"):
            if file_hash(run_dir / name) != publication["files"][name]:
                raise ValueError(f"Cloud publication checksum mismatch: {name}")
    log = read_json(run_dir / "execution_log.json")
    frame = pd.read_csv(run_dir / "forecast.csv")

    if not frame["forecast_mode"].eq(EXPERIMENTAL_MODE).all():
        raise ValueError("Forecast is not marked experimental.")

    frame = frame.sort_values("horizon_hours")
    if frame["horizon_hours"].tolist() != list(range(1, 25)):
        raise ValueError("Expected exactly 24 forecast horizons.")

    for column in (
        "prediction_time_utc",
        "valid_time_utc",
        "generated_at_utc",
    ):
        frame[column] = pd.to_datetime(
            frame[column], utc=True, errors="raise"
        )
        if frame[column].isna().any():
            raise ValueError(f"Missing timestamp: {column}")

    if (
        frame["prediction_time_utc"].nunique() != 1
        or frame["generated_at_utc"].nunique() != 1
    ):
        raise ValueError("Expected one cutoff and generation time.")

    origin = frame["prediction_time_utc"].iloc[0]
    generated = frame["generated_at_utc"].iloc[0]

    if (
        origin != pd.Timestamp(log["input_cutoff_utc"])
        or generated != pd.Timestamp(log["generated_at_utc"])
    ):
        raise ValueError("Forecast and execution log timestamps differ.")

    expected = origin + pd.to_timedelta(
        frame["horizon_hours"].to_numpy(), unit="h"
    )
    if not pd.DatetimeIndex(frame["valid_time_utc"]).equals(
        pd.DatetimeIndex(expected)
    ):
        raise ValueError("Incorrect forecast target timestamps.")

    columns = [details[0] for details in METRICS.values()]
    frame[columns] = frame[columns].apply(pd.to_numeric, errors="raise")
    if not np.isfinite(frame[columns].to_numpy(float)).all():
        raise ValueError("Missing or invalid forecast values.")

    if not frame["rain_probability"].between(0, 1).all():
        raise ValueError("Invalid rain probabilities.")
    if not frame["humidity_pct"].between(0, 100).all():
        raise ValueError("Invalid humidity predictions.")

    nonnegative = [
        "us_aqi", "uv_index", "precipitation_mm", "wind_speed_ms"
    ]
    if frame[nonnegative].lt(0).any().any():
        raise ValueError("Unexpected negative predictions.")

    return log, prepare_display(frame)


def load_evaluation(run_dir):
    """Select the latest completed check bound to these forecast files."""
    hashes = {
        name: file_hash(run_dir / name)
        for name in ("forecast.csv", "baseline_predictions.csv")
    }

    candidates = []
    for path in (run_dir / "evaluations").glob(
        "*/evaluation_metadata.json"
    ):
        try:
            metadata = read_json(path)
            if metadata.get("input_hashes") != hashes:
                continue

            folder = path.parent
            if not (folder / "timing.csv").is_file():
                continue

            checked = pd.Timestamp(metadata["checked_at_utc"])
            if checked.tzinfo is None:
                continue

            # A no-API pending check is complete only when no eligible
            # interval had ended at its recorded check time.
            generated = pd.Timestamp(
                metadata["forecast_generated_at_utc"]
            )
            timing = pd.read_csv(folder / "timing.csv")
            targets = pd.to_datetime(
                timing["valid_time_utc"], utc=True, errors="raise"
            )
            eligible = (
                targets.sub(pd.Timedelta(hours=1)).ge(generated)
                & targets.le(checked)
            )
            scores_path = folder / "scores.csv"

            if eligible.any() and not scores_path.is_file():
                continue

            scores = (
                pd.read_csv(scores_path) if scores_path.is_file() else None
            )
            candidates.append((checked, metadata, scores))
        except ERRORS:
            continue

    if not candidates:
        return None

    return max(candidates, key=lambda item: item[0])


def style_chart(figure, label):
    figure.update_layout(
        height=400,
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"color": "#172B4D", "size": 13},
        margin={"l": 20, "r": 20, "t": 25, "b": 25},
        yaxis_title=label,
        hovermode="x unified",
        legend_title_text="",
    )
    figure.update_xaxes(showgrid=False)
    figure.update_yaxes(gridcolor="#E8EEF5", zeroline=False)
    return figure


def historical_overview(frame, log):
    from weather_summary import coverage

    cutoff = pd.Timestamp(log["origin_utc"])
    start, end, _, extra = coverage(frame, cutoff)
    if start != cutoff or extra:
        raise ValueError("Unexpected historical forecast window.")
    st.title("Karachi · Historical weather overview")
    st.write(f"**{format_time(start)} → {format_time(end)}**")
    st.caption(f"Historical replay · Input cutoff {format_time(cutoff)} · "
               f"Replay started {format_time(log['started_at_utc'])}")
    st.info("This demo uses past inputs to recreate a 24-hour forecast. "
            "The values are model predictions for that period, not observations or current warnings.")
    hourly_overview(frame, 0, f"karachi_demo_{start.tz_convert('Asia/Karachi'):%Y%m%d}_PKT.csv", demo=True)


def historical_report(alerts, report, frame):
    from weather_summary import coverage

    origin = pd.Timestamp(alerts["prediction_time_utc"])
    start, end, _, _ = coverage(frame, origin)
    st.title("Karachi · Historical alerts and report")
    st.write(f"**{format_time(start)} → {format_time(end)}**")
    st.caption(f"Historical replay · Checked {format_time(alerts['evaluated_at_utc'])}")
    st.info("This replay checked predicted air quality and UV only. "
            "These saved flags are historical. No current warnings are shown.")
    st.subheader("Forecast flags")
    names = {"us_aqi": "US AQI", "uv_index": "UV index"}
    st.caption("Times below mark hour endings in Karachi. Each category describes the peak.")
    for alert in alerts["alerts"]:
        name = names.get(alert["metric"], alert["metric"])
        hours = alert["flagged_hours"]
        first = format_time(alert["first_target_time_utc"])
        last = format_time(alert["last_target_time_utc"])
        span = first if first == last else f"{first} → {last}"
        with st.container(border=True):
            st.markdown(f"**{name} · {alert['category_at_peak']}**")
            st.write(f"**{hours} flagged {'hour' if hours == 1 else 'hours'}** · {span}")
            st.write(f"Peak {name} **{alert['peak_predicted_value']:.2f}** "
                     f"at {format_time(alert['peak_target_time_utc'])}")
    if not alerts["alerts"]:
        st.write("No saved AQI or UV flags.")
    with st.expander("How the demo checked the forecast"):
        st.write(f"Checked {alerts['forecast_rows_checked']} hourly predictions.")
        for key, rule in alerts["rules"].items():
            st.write(f"**{names.get(key, key)}** · {rule}")
        st.caption("Rain alerts were disabled. Alert accuracy has not been assessed.")
        if alerts.get("notifications_sent") is False:
            st.caption("No notifications were sent.")
    st.subheader("Karachi weather brief")
    t, h, speed = frame.temperature_c, frame.humidity_pct, frame.wind_speed_ms
    st.write(f"The models predicted **{t.min():.1f}–{t.max():.1f} °C** in Karachi, "
             f"with humidity of {h.min():.0f}–{h.max():.0f}% and wind speeds of "
             f"{speed.min():.1f}–{speed.max():.1f} m/s.")
    st.write(f"Total predicted precipitation was **{frame.precipitation_mm.sum():.2f} mm**. "
             f"The highest rain chance for any single hour was {frame.rain_probability.max():.1%}.")
    st.caption("Hourly rain probabilities are uncalibrated. The brief uses the saved model output.")
    with st.expander("Read the original historical report"):
        st.markdown(report)
    st.download_button(
        "Download complete report",
        report,
        file_name="AgentWeather_historical_report.md",
        mime="text/markdown",
    )


def validate_saved_report(report, metadata, run_id):
    """Check the saved narrative and both editor records belong to this run."""
    if (
        not isinstance(metadata, dict)
        or metadata.get("agent_run_id") != run_id
        or metadata.get("mode") != "experimental_mixed_source"
        or metadata.get("notifications_sent") is not False
        or f"Run: {run_id}" not in report.splitlines()
    ):
        raise ValueError("Saved report does not match this experimental run.")
    for key in ("report_editor", "alert_editor"):
        editor = metadata.get(key)
        if not isinstance(editor, dict) or editor.get("run_id") != run_id:
            raise ValueError("Report editor belongs to a different run.")
        method = editor.get("method")
        if method not in ("groq_sentence_ordering", "deterministic_template"):
            raise ValueError("Unknown saved report method.")
        if method == "groq_sentence_ordering" and (
            editor.get("request_sent") is not True
            or editor.get("http_status") != 200
            or editor.get("fallback_reason") is not None
        ):
            raise ValueError("Inconsistent Groq success metadata.")


def load_saved_report(run_dir):
    """Load only the selected run's report, checking published file hashes."""
    names = ("report.md", "report_metadata.json")
    publication_path = None
    if run_dir.parent == CLOUD_DIR:
        publication_path = CLOUD_DIR.parent / "publication.json"
    elif run_dir.parent in (EVALUATED_DIR, HISTORY_DIR):
        publication_path = run_dir / "publication.json"
    publication = read_json(publication_path) if publication_path else None
    declared = publication.get("files", {}) if publication else {}
    present = [(run_dir / name).is_file() for name in names]
    if not any(present) and not any(name in declared for name in names):
        return None
    if not all(present):
        raise ValueError("Saved report or metadata is missing.")
    contents = {name: (run_dir / name).read_bytes() for name in names}
    if publication is not None:
        if publication.get("run_id") != run_dir.name:
            raise ValueError("Report publication run ID differs.")
        for name, content in contents.items():
            if sha256(content).hexdigest() != declared.get(name):
                raise ValueError(f"Saved report checksum mismatch: {name}")
    report = contents["report.md"].decode("utf-8")
    metadata = json.loads(contents["report_metadata.json"].decode("utf-8"))
    validate_saved_report(report, metadata, run_dir.name)
    return report, metadata


def alerts_header(frame, log, archived, source_name):
    from weather_summary import coverage
    now = pd.Timestamp.now(tz="UTC")
    issued = pd.Timestamp(log["generated_at_utc"])
    if issued > now:
        raise ValueError("Forecast generation time is in the future.")
    start, end, _, extra = coverage(frame, now)
    st.title("Karachi · Alerts and report")
    st.write(f"**{format_time(start)} → {format_time(end)}**")
    st.caption(f"{source_name} · Generated {format_time(issued)} · "
               f"Input cutoff {format_time(log['input_cutoff_utc'])}")
    if now >= end:
        st.warning("This forecast has ended. Flags below refer to the saved period.")
    elif archived:
        st.info("Saved archive or demo. Flags refer to this run only.")
    elif now - issued > pd.Timedelta(hours=3):
        st.warning("This forecast is over three hours old. Check for a newer run.")
    st.caption("Experimental project flags only. No notifications sent. Check official local advisories. "
               "Accuracy with recent GFS inputs is unverified.")
    if extra:
        st.caption(f"Screening excludes the final {extra} hours of seven-day estimates. "
                   "The weather brief includes them. Their live accuracy is unverified.")
    elif "source" not in frame:
        st.caption("Original model hours. Some intervals may have begun before generation.")


def alert_cards(frame, metadata):
    from alert_brief import GROUPS, readable_window
    hazards = metadata.get("hazards")
    if not isinstance(hazards, dict) or hazards.get("version") != 1:
        st.warning("Compatible screening results are unavailable for this run.")
        return
    screened = frame if "source" not in frame else frame[frame.source.isin(["Selected models", "Extended models"])]
    windows = hazards.get("windows")
    if not isinstance(windows, list):
        st.warning("The saved alert list is unavailable.")
        return
    st.subheader("Forecast flags")
    st.caption(f"Six weather and air-quality categories · {len(screened)} model hours · "
               f"{len(windows)} flagged {'window' if len(windows) == 1 else 'windows'}")
    if not windows:
        st.info("No project thresholds were crossed during the screened hours.")
    for item in windows:
        try:
            period = readable_window(item, screened.valid_time_utc)
        except (ValueError, TypeError, KeyError, AttributeError):
            st.warning("A saved alert could not be verified. Review the original report.")
            continue
        with st.container(border=True):
            heading = f"**{item['label']}** · {item['severity']} · {item['hours']} h"
            if item["severity"] == "Elevated":
                st.error(heading)
            else:
                st.warning(heading)
            extreme = "Minimum" if item["label"] == "Cold" else "Peak"
            st.write(f"**{period}** · {extreme} {item['peak']:.2f} {item['unit']}")
            for group in GROUPS:
                st.markdown(f"**{group}** — {item['messages'][group]}")
    with st.expander("Screening rules and timing"):
        st.dataframe(pd.DataFrame(hazards["checks"]), hide_index=True, width="stretch")
        st.caption("Each flag spans the start of the first affected hour through the end of the last. "
                   "The saved report lists hour endings. The highest level reached applies to the window. "
                   "Project rules use hourly precipitation and wind speed.")


def experimental_report(frame, run_dir):
    from alert_brief import briefing


    try:
        saved = load_saved_report(run_dir)
    except ERRORS:
        st.warning("The saved report could not be verified. Showing a summary of the selected forecast instead.")
        saved = None
    if saved is not None:
        report, metadata = saved
        alert_cards(frame, metadata)
        st.subheader("Karachi weather brief")
        for paragraph in briefing(frame):
            st.write(paragraph)
        st.write(wind_summary(frame))
        st.caption("Summary calculated from saved values. Rain probabilities are uncalibrated. "
                   "Times on the hourly chart mark interval ends.")
        with st.expander("Read the original agent report"):
            st.markdown(report, unsafe_allow_html=False)
        st.download_button(
            "Download complete report", report,
            file_name=f"AgentWeather_report_{run_dir.name}.md", mime="text/markdown",
        )
        with st.expander("Report generation details"):
            for label, key in (("Weather report", "report_editor"), ("Alert-policy explanation", "alert_editor")):
                details = metadata[key]
                st.write(label + ":", details["method"])
                if details.get("fallback_reason"):
                    st.write("Fallback reason:", details["fallback_reason"])
                if details["method"] == "groq_sentence_ordering":
                    st.write("Model:", details.get("model", "Not recorded"))
            st.caption("The editor orders approved sentences only. Notifications remain disabled.")
        return


    st.info("No verified agent report or alert guidance is available. Showing saved values only.")
    st.write(
        f"For the saved prediction period, temperature ranges from "
        f"{frame['temperature_c'].min():.1f} to "
        f"{frame['temperature_c'].max():.1f} °C, with humidity from "
        f"{frame['humidity_pct'].min():.0f}% to "
        f"{frame['humidity_pct'].max():.0f}%."
    )
    st.write(
        f"Predicted modelled AQI ranges from {frame['us_aqi'].min():.1f} "
        f"to {frame['us_aqi'].max():.1f}. "
        f"The highest predicted UV Index is {frame['uv_index'].max():.2f}."
    )
    st.write(
        f"The sum of hourly precipitation predictions is "
        f"{frame['precipitation_mm'].sum():.2f} mm. Individual-hour rain "
        f"probabilities range from "
        f"{100 * frame['rain_probability'].min():.1f}% to "
        f"{100 * frame['rain_probability'].max():.1f}%."
    )
    st.write(wind_summary(frame))
    st.caption(
        "This summary is generated from saved numbers, without an LLM. "
        "Accuracy with GFS inputs and rain-probability calibration are "
        "not established."
    )


def experimental_performance(run_dir):
    st.subheader("Selected forecast scores")
    st.write(
        "Comparison with ERA5 reanalysis and CAMS estimates, "
        "not independent station observations."
    )

    evaluation = load_evaluation(run_dir)
    if evaluation is None:
        st.info(
            "No completed evaluation matching these forecast files was found. "
            "For saved scores, select an evaluated archive run in the sidebar. "
            "New forecasts are evaluated separately after their target hours have elapsed."
        )
        return

    checked, _metadata, scores = evaluation
    st.caption(f"Latest saved evaluation: {format_time(checked)}")
    st.caption(
        "This page does not fetch new references. Results reflect the saved "
        "evaluation time, even if more target hours have since passed."
    )

    if scores is None:
        st.info("Pending: no eligible intervals had ended at this check.")
        return

    required = {
        "metric", "method", "scored_hours", "reference_pending_hours",
        "excluded_other_hours", "eligible_elapsed_hours",
        "mae", "rmse", "brier_score",
    }
    if not required.issubset(scores.columns):
        raise ValueError("Experimental score columns are incomplete.")

    if scores.duplicated(["metric", "method"]).any():
        raise ValueError("Duplicate experimental scores.")

    options = {
        label: details[0] for label, details in METRICS.items()
    }
    options["Wind direction"] = "wind_direction_deg"

    selected = st.selectbox("Metric to compare", list(options))
    metric = options[selected]
    rows = scores.loc[scores["metric"].eq(metric)].copy()

    if set(rows["method"]) != {
        "selected_models", "persistence", "previous_day"
    }:
        raise ValueError("Expected model and both baseline scores.")

    count_columns = [
        "scored_hours", "reference_pending_hours",
        "excluded_other_hours", "eligible_elapsed_hours",
    ]
    for column in count_columns:
        rows[column] = pd.to_numeric(rows[column], errors="raise")
        if rows[column].isna().any() or rows[column].lt(0).any():
            raise ValueError("Invalid evaluation counts.")
        if rows[column].nunique() != 1:
            raise ValueError("Methods were not evaluated on matching counts.")

    count = int(rows["scored_hours"].iloc[0])
    pending = int(rows["reference_pending_hours"].iloc[0])
    excluded = int(rows["excluded_other_hours"].iloc[0])

    cards = st.columns(3)
    cards[0].metric("Hours scored", count)
    cards[1].metric("Reference pending", pending)
    cards[2].metric("Other exclusions", excluded)

    if not count:
        st.info("Reference pending or no comparable hours. No score is available.")
        return

    measure = (
        "brier_score"
        if metric == "rain_probability"
        else st.radio("Error measure", ["rmse", "mae"], horizontal=True)
    )
    rows[measure] = pd.to_numeric(rows[measure], errors="raise")
    if not np.isfinite(rows[measure].to_numpy(float)).all():
        raise ValueError("Missing or invalid scores for evaluated hours.")

    rows["Method"] = rows["method"].map(MODEL_NAMES)
    label = "Brier score" if measure == "brier_score" else measure.upper()
    if metric == "wind_direction_deg":
        label += " (angular degrees)"

    st.write("**Lower is better.** All three methods use the same eligible hours.")
    figure = px.bar(
        rows,
        x="Method",
        y=measure,
        color_discrete_sequence=["#2563EB"],
    )
    style_chart(figure, label)
    figure.update_layout(hovermode="closest")
    st.plotly_chart(figure, width="stretch")

    columns = (
        ["Method", "scored_hours", "brier_score"]
        if metric == "rain_probability"
        else ["Method", "scored_hours", "mae", "rmse"]
    )
    st.dataframe(rows[columns].round(4), hide_index=True, width="stretch")
    st.caption(
        "Partial results from one forecast run do not establish reliability. "
        "The evaluator excludes intervals starting before forecast generation."
    )


def historical_performance(demo=False):
    if demo:
        st.title("Karachi · Historical model performance")
        st.caption("These scores cover the October test period. The November demo replay is separate.")
    else:
        st.subheader("Historical model performance")
    st.write(
        "October 2026 held-out testing: 720 prediction times, "
        "with forecast horizons from 1 to 24 hours."
    )
    st.caption(
        "Models were selected on earlier validation data. "
        "These results do not validate the recent GFS-input experiment."
    )

    from performance_summary import history
    scores = pd.read_csv(TEST_DIR / "regression_by_horizon.csv")
    options = {k: v for k, v in METRICS.items() if v[0] in set(scores.metric)}
    selected = st.selectbox("Metric to compare", list(options), key="history_metric")
    metric, unit = options[selected]
    scope = st.radio("Forecast lead", ["All 24 leads", "Exactly +24 hours"], horizontal=True)
    lead = 24 if scope == "Exactly +24 hours" else None
    rows = history(scores, metric, lead)
    rows["Model"] = rows.model.map(lambda m: MODEL_NAMES.get(m, m))
    if lead is None:
        st.caption("Simple mean of 24 hourly scores. Mean R² differs from R² computed on pooled predictions.")
    else:
        st.caption("Scores for the single target exactly 24 hours after the input cutoff.")
    st.dataframe(rows[["Model", "rmse", "mae", "r2"]].rename(
        columns={"rmse": "RMSE", "mae": "MAE", "r2": "R²"}).round(5), hide_index=True, width="stretch")
    st.caption("Lower RMSE and MAE are better. Higher R² is better. The previous-day baseline uses "
               "the value 24 hours before each target.")
    measure = st.radio("Chart measure", ["RMSE", "MAE", "R²"], horizontal=True)
    column = "r2" if measure == "R²" else measure.lower()
    best = rows[column].max() if column == "r2" else rows[column].min()
    winners = rows.loc[rows[column].eq(best), "Model"]
    direction = "Highest" if column == "r2" else "Lowest"
    st.write(f"**{direction} {measure}** · {', '.join(winners)} ({best:.5f})")
    colors = {name: ("#64748B" if "baseline" in name.lower() else "#1564BC")
              for name in rows["Model"]}
    figure = px.bar(rows, x="Model", y=column, color="Model", color_discrete_map=colors,
                    text=column, labels={column: measure})
    figure.update_traces(texttemplate="%{y:.5f}", textposition="outside", cliponaxis=False)
    figure.update_layout(showlegend=False, barmode="overlay")
    style_chart(figure, measure if column == "r2" else f"{measure} · {unit}")
    st.plotly_chart(figure, width="stretch")
    with st.expander("Compare scores from 1 to 24 hours ahead"):
        detail = scores.loc[scores["metric"].eq(metric)].copy()
        detail["Model"] = detail["model"].map(
            lambda value: MODEL_NAMES.get(value, value)
        )
        figure = px.line(
            detail.sort_values("horizon_hours"),
            x="horizon_hours",
            y=column,
            color="Model", markers=True,
            labels={"horizon_hours": "Hours ahead", column: measure},
        )
        figure.update_xaxes(tickvals=[1, 3, 6, 9, 12, 15, 18, 21, 24])
        style_chart(figure, measure)
        st.plotly_chart(figure, width="stretch")

    st.info(
        "Test performance was mixed. Selected models did not consistently "
        "beat simple baselines. These test results were not used for retuning."
    )

    with st.expander("Rain probability and wind direction · all leads"):
        for filename, title in (
            ("rain_summary.csv", "Rain probability"),
            ("wind_direction_summary.csv", "Wind direction"),
        ):
            st.markdown(f"**{title}**")
            table = pd.read_csv(TEST_DIR / filename)
            table["model"] = table["model"].map(
                lambda m: MODEL_NAMES.get(m, m.replace("_", " ").capitalize())
            )
            st.dataframe(
                table.rename(columns={
                    "model": "Model", "mean_brier_score": "Mean Brier score",
                    "mean_angular_mae_deg": "Mean angular MAE (°)",
                    "mean_angular_rmse_deg": "Mean angular RMSE (°)",
                    "horizons_evaluated": "Forecast leads",
                }),
                hide_index=True,
                width="stretch",
            )
        st.caption(
            "Lower Brier scores and angular errors are better. "
            "Rain-probability calibration is not established."
        )


def historical_analysis():
    st.title("Karachi · Historical analysis")
    st.caption("November 2025 to July 2026 · ERA5 weather and CAMS modelled air quality. "
               "These training data stay the same when you change the sidebar forecast.")
    path = EDA_DIR / "summary.json"
    if path.is_file():
        metrics = json.loads(path.read_text(encoding="utf-8"))
        left, right = st.columns(2)
        key = left.selectbox("Weather or air quality", list(metrics),
                             format_func=lambda k: metrics[k]["label"])
        item = metrics[key]
        views = ["Daily trend", "By hour", "Distribution"]
        if key == "wind_direction_deg":
            views = ["Distribution"]
        view = right.selectbox("View", views)
        label = item["label"]
        if "wet" in item:
            st.write(f"**{item['wet']:,} of {item['n']:,} hours** had more than 0 mm. "
                     "This historical frequency doesn’t predict the chance of rain today.")
        if view == "Distribution":
            counts, edges = item["hist"]
            bins = [f"{a:.3g} to {b:.3g}" for a, b in zip(edges, edges[1:])]
            if key == "wind_direction_deg":
                st.write("Wind direction shows where the wind came from. Both 0° and 360° mean north.")
            elif "wet" in item and item["wet"]:
                if st.checkbox("Show only hours above 0 mm"):
                    counts, edges = item["positive"]
                    bins = [f"{a:.3g} to {b:.3g}" for a, b in zip(edges, edges[1:])]
            peak = counts.index(max(counts))
            st.write(f"The most common range was **{bins[peak]}** ({counts[peak]:,} hours).")
            fig = px.bar(x=[(a+b)/2 for a,b in zip(edges, edges[1:])], y=counts,
                         labels={"x": label, "y": "Hours"}, hover_name=bins)
            fig.update_layout(bargap=0.04)
            st.caption("Each bar counts hours in a range. The first range can include small positive values.")
        else:
            hourly = view == "By hour"
            values = item["hourly" if hourly else "daily"]
            x = ([f"{hour:02d}:00" for hour in range(24)] if hourly else
                 pd.date_range("2025-11-01", periods=len(values)).strftime("%Y-%m-%d").tolist())
            stat = "Hourly average" if hourly else item["stat"]
            axis = "Hour in Karachi (PKT)" if hourly else "Date (UTC)"
            if not hourly and "wet" in item:
                label = label.replace("mm/hour", "mm")
            peak = values.index(max(values))
            when = x[peak] + " PKT" if hourly else x[peak] + " UTC"
            st.write(f"**{stat}** was highest at **{when}** ({max(values):.3g}).")
            fig = px.line(x=x, y=values, labels={"x": axis, "y": f"{stat} · {label}"},
                          markers=hourly)
            if hourly:
                fig.update_xaxes(type="category", dtick=3)
                st.caption("Each point averages the same local hour across the training period.")
                if key in ("temperature_c", "humidity_pct"):
                    st.caption("The abrupt changes also appear in the source data.")
        fig.update_layout(height=380, margin=dict(t=15, b=15))
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("Compare all metrics in the original charts"):
            historical_charts()
    else:
        historical_charts()


def historical_charts():
    choices = {
        "Seasonal trends": (
            "02_daily_trends.png",
            "Daily summaries show changes across the training period.",
        ),
        "Daily patterns": (
            "03_hourly_patterns.png",
            (
                "Karachi-hour averages include abrupt temperature and humidity "
                "patterns present in the source data."
            ),
        ),
        "Value distributions": (
            "01_distributions.png",
            "Rain was rare, limiting the evidence available for rainfall modelling.",
        ),
    }
    selected = st.selectbox("Choose an analysis", list(choices))
    filename, explanation = choices[selected]
    st.write(explanation)
    path = EDA_DIR / filename
    if path.is_file():
        st.image(str(path), width="stretch")
    else:
        st.warning(f"Saved chart not found: {filename}")
    st.caption("Historical training summaries, not current observations.")


def show_period(frame, origin, generated, experimental, archived=False):
    first = frame["valid_time_utc"].iloc[0]
    last = frame["valid_time_utc"].iloc[-1]
    st.write(f"**Prediction period:** {format_time(first)} to {format_time(last)}")
    st.caption(
        f"Input cutoff: {format_time(origin)}. "
        f"Generated: {format_time(generated)}."
    )
    if experimental:
        now = pd.Timestamp.now(tz="UTC")
        generated_time = pd.Timestamp(generated)
        age_hours = (now - generated_time).total_seconds() / 3600
        input_age = (now - pd.Timestamp(origin)).total_seconds() / 3600
        st.caption(
            f"Forecast age: {age_hours:.1f} hours. "
            f"Input cutoff age: {input_age:.1f} hours."
        )
        if age_hours < 0:
            raise ValueError("Forecast generation time is in the future.")
        if archived:
            st.info(
                "Archived forecast — retained for review and accuracy comparisons. "
                "Its age does not indicate a problem with the latest forecast."
            )
        if not archived and age_hours > 3:
            st.warning(
                "Stale results: this forecast was generated more than 3 hours ago. "
                "A newer forecast has not been published here. "
                "This freshness threshold is a display rule, not an accuracy test."
            )
        if now > last:
            if archived:
                st.caption("This archived prediction period has ended.")
            else:
                st.warning("This saved prediction period has ended.")
        else:
            st.caption(
                "This is a saved experimental forecast. Refresh reads files; "
                "it does not collect weather or generate a new forecast."
            )



def render_saved_aqi_review():
    import plotly.graph_objects as go
    from performance_summary import review_table

    st.subheader("Forecast error vs validation")
    st.caption("This saved review covers a batch of earlier forecasts. Changing the sidebar forecast "
               "does not change it. ERA5 and CAMS provide the reference estimates.")
    path = BASE_DIR / "aqi_drift_review.json"
    if not path.is_file():
        st.info("No saved review is available.")
        return
    review = json.loads(path.read_text(encoding="utf-8-sig"))
    if review["metric"] != "us_aqi" or review["drift_type"] != "model_error_review":
        raise ValueError("Unexpected review type.")
    if review.get("time_utc"):
        st.caption("Reviewed " + format_time(review["time_utc"]))
    records = review.get("metric_reviews")
    if not records:
        records = [dict(Output="us_aqi", Measure="RMSE", Error=review.get("score"),
                        Reference=review.get("threshold"), Status={
                            "flagged_for_review_locally": "Flagged for review",
                            "below_or_equal_to_reference": "Within reference"
                        }.get(review.get("action_taken"), "Insufficient data"))]
    table = review_table(records)
    flagged = table.Status.eq("Flagged for review")
    missing = table.Status.eq("Insufficient data")
    a, b, c = st.columns(3)
    a.metric("Flagged for review", int(flagged.sum()))
    b.metric("Within reference", int((~flagged & ~missing).sum()))
    c.metric("Insufficient data", int(missing.sum()))
    if flagged.any():
        st.warning("Review requested for " + ", ".join(table.loc[flagged, "Output"]) + ".")
    st.caption("A flag calls for investigation. It does not establish the cause or confirm retraining.")
    plot = table.dropna(subset=["Difference (%)"]).sort_values("Difference (%)")
    if not plot.empty:
        values = plot["Difference (%)"].tolist()
        fig = go.Figure(go.Bar(y=plot.Output.tolist(), x=values, orientation="h",
                               marker_color=["#B45309" if v > 0 else "#137568" for v in values],
                               hovertemplate="%{y} · %{x:+.1f}%<extra></extra>"))
        style_chart(fig, "")
        fig.update_layout(hovermode="closest", height=max(260, 46*len(plot)+64))
        fig.update_xaxes(title="Error relative to validation (%)", ticksuffix="%",
                         zeroline=True, zerolinecolor="#475569", zerolinewidth=2)
        fig.update_yaxes(automargin=True)
        st.plotly_chart(fig, width="stretch")
    st.caption("Positive values mean higher error. Each output uses its own validation error at matching leads. "
               "The chart omits missing scores and zero references. Humidity errors use percentage points.")
    st.dataframe(table.round(5), hide_index=True, width="stretch")
    st.download_button("Download drift review", table.to_csv(index=False).encode("utf-8-sig"),
                       file_name="karachi_error_review.csv", mime="text/csv")


def editor_activity(metadata):
    rows = []
    for label, key in (("Weather report", "report_editor"), ("Alert explanation", "alert_editor")):
        editor = metadata[key]
        reason = editor.get("fallback_reason")
        sent = editor.get("request_sent")
        if editor["method"] == "groq_sentence_ordering":
            status = "Succeeded"
        elif sent is True:
            status = "Failed"
        elif reason == "missing_api_key":
            status = "Configuration error"
        elif reason == "hourly_refresh":
            status = "Hourly refresh"
        elif reason == "disabled":
            status = "Skipped"
        else:
            status = "Unknown"
        usage = editor.get("usage") or {}
        rows.append({
            "Task": label,
            "Status": status,
            "Output": "Groq ordering" if status == "Succeeded" else "Template",
            "Latency (ms)": editor.get("latency_ms") if sent is True else None,
            "Tokens": usage.get("total_tokens"),
            "HTTP": editor.get("http_status"),
            "Reason": str(reason).replace("_", " ") if reason else "—",
        })
    return rows


def historical_activity(log, frame, alerts, monitoring):
    events = log.get("events") or []
    windows = alerts["alerts"]
    flags = monitoring.get("flagged_metrics")
    st.title("Karachi · Historical agent activity")
    st.caption(f"Replay started {format_time(log['started_at_utc'])} · "
               f"Workflow {log['status']} · All times in Karachi")
    st.write(f"**Forecast period** · {format_time(log['origin_utc'])} → "
             f"{format_time(frame['valid_time_utc'].iloc[-1])}")
    cards = st.columns(4)
    cards[0].metric("Logged events", len(events) if events else "—")
    cards[1].metric("Hourly predictions", len(frame))
    cards[2].metric("Alert windows", len(windows))
    cards[3].metric("Flagged inputs", len(flags) if flags is not None else "—")
    st.caption("Alert windows describe historical predictions. Input flags compare the data "
               "used for the replay with the training data.")
    st.subheader("Workflow timeline")
    if events:
        rows = []
        for event in events:
            stamp = pd.Timestamp(event["timestamp_utc"]).tz_convert("Asia/Karachi")
            rows.append({"Time (PKT)": stamp.strftime("%d %b %H:%M:%S"),
                         "Step": event["node"].replace("_", " ").capitalize(),
                         "Status": event["status"].capitalize(), "Result": event["message"]})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else:
        st.info("No event timeline was saved for this replay.")
    st.subheader("Historical forecast flags")
    st.caption("The replay checked US AQI and UV. Times mark hour endings. These flags are historical.")
    for item in windows:
        name = {"us_aqi": "US AQI", "uv_index": "UV index"}.get(item["metric"], item["metric"])
        n = item["flagged_hours"]
        with st.container(border=True):
            st.write(f"**{name} · {item['category_at_peak']}** · {n} flagged "
                     + ("hour" if n == 1 else "hours"))
            st.write(f"Peak {item['peak_predicted_value']:.2f} at {format_time(item['peak_target_time_utc'])}")
            st.caption(f"{format_time(item['first_target_time_utc'])} → "
                       f"{format_time(item['last_target_time_utc'])}")
    if not windows:
        st.write("No saved alert windows.")
    if alerts.get("notifications_sent") is False:
        st.caption("No notifications were sent.")
    st.subheader("Input monitoring")
    if flags:
        st.warning("Inputs flagged for review · " + ", ".join(flags))
    elif monitoring.get("quality_passed") and monitoring.get("status") == "no_screening_flags":
        st.success("Input quality checks passed. No distribution thresholds were crossed.")
    else:
        st.write(str(monitoring.get("status", "Unavailable")).replace("_", " ").capitalize())
    if monitoring.get("performance_drift_assessed") is False:
        st.caption("This replay did not check for changes in forecast accuracy.")
    if monitoring.get("retraining_triggered") is False:
        st.caption("No retraining was triggered.")
    if monitoring.get("metric_results"):
        with st.expander("Input checks by metric"):
            rules = monitoring.get("screening_rules", {})
            st.caption(f"Compared {monitoring['window_hours']} input hours with "
                       f"{monitoring['reference_rows']:,} training hours. Wind direction was excluded.")
            if "absolute_standardized_mean_shift_gte" in rules and "outside_training_range_fraction_gte" in rules:
                st.write(f"Review threshold · Mean shift of at least "
                         f"{rules['absolute_standardized_mean_shift_gte']:g} training standard deviation "
                         f"or at least {rules['outside_training_range_fraction_gte']:.0%} "
                         "of values outside the training range.")
            st.dataframe(pd.DataFrame([{
                "Input": r["metric"].replace("_", " "),
                "Absolute mean shift (SD)": r["absolute_standardized_mean_shift"],
                "Outside range (%)": 100 * r["outside_training_range_fraction"],
                "Flagged": r["screening_flag"],
            } for r in monitoring["metric_results"]]), hide_index=True, width="stretch")
    st.subheader("Report and LLM calls")
    if log.get("report_method") == "deterministic_template":
        st.write("The replay used a saved template to write the report. No LLM was used for this step.")
    st.caption("Per-call failures and latency are unavailable for this historical run.")
    with st.expander("Run details"):
        st.write("Run ID", log["run_id"])
        st.write("Input cutoff", format_time(log["origin_utc"]))
        if log.get("finished_at_utc"):
            st.write("Replay finished", format_time(log["finished_at_utc"]))


def run_activity(log, frame, run_dir, archived, source_name):
    from activity_summary import timeline, drift_summary, call_summary
    from weather_summary import coverage

    now = pd.Timestamp.now(tz="UTC")
    issued = pd.Timestamp(log["generated_at_utc"])
    if issued > now:
        raise ValueError("Forecast generation time is in the future.")
    start, end, _, extra = coverage(frame, now)
    st.title("Karachi · Agent activity")
    st.caption(f"{source_name} · Generated {format_time(issued)} · Workflow {log['status']}")
    if now >= end:
        st.warning("This forecast period has ended. Activity belongs to the saved run.")
    elif archived:
        st.info("Viewing an archived or demo run.")
    elif now - issued > pd.Timedelta(hours=3):
        st.warning("This saved run is over three hours old.")
    try:
        saved = load_saved_report(run_dir)
    except ERRORS:
        saved = None
        st.warning("Report verification failed. Alert and editor details are unavailable.")
    rows = editor_activity(saved[1]) if saved else []
    events = timeline(log)
    calls, failed, latency = call_summary(rows)
    a, b, c, d = st.columns(4)
    a.metric("Agent events", len(events) if events else "—")
    b.metric("Groq calls sent", calls if rows and all(r["Status"] != "Unknown" for r in rows) else "—")
    c.metric("Failed calls", failed if rows and all(r["Status"] != "Unknown" for r in rows) else "—")
    d.metric("Mean latency", latency)
    st.caption("Latency covers recorded requests, including failed attempts. A dash means the total or timing is unavailable.")
    st.subheader("Agent timeline")
    if events:
        for event in events:
            with st.container(border=True):
                st.write(f"**{event['Agent']}** · {event['Time (PKT)']} PKT · {event['Status']}")
                st.write(event["Decision"].replace(" 1 flagged windows.", " 1 flagged window.")
                        )
    else:
        st.info("No agent events are available for this run.")
    st.subheader("Data drift")
    level, message = drift_summary(log)
    getattr(st, level)(message)
    st.caption("This check compares inputs with training data. Model Performance shows separate error reviews, "
               "which can cover older forecasts. A weather alert can occur even when inputs pass screening.")
    if saved:
        st.caption(f"Experimental flags only. No external notifications sent. "
                   f"Supplemental hours excluded from screening · {extra}. Check official local advisories.")
        alert_cards(frame, saved[1])
        st.subheader("Groq activity")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.subheader("Failures and fallbacks")
        for row in rows:
            status = row["Status"]
            if status == "Succeeded":
                continue
            text = f"{row['Task']} · {status} · {row['Reason']}. Used the saved template."
            if status in ("Failed", "Configuration error"):
                st.warning(text)
            else:
                st.info(text)
        if all(r["Status"] == "Succeeded" for r in rows):
            st.success("Both editor calls succeeded.")
        st.caption("These outcomes cover this run only. Skips and configuration errors occur before a request is sent.")
    else:
        st.info("Saved alerts and Groq outcomes are unavailable. Failure counts are unknown.")
    with st.expander("Run details"):
        st.write("Run ID", run_dir.name)
        st.write("Input cutoff", format_time(log["input_cutoff_utc"]))
        st.write(f"Forecast period · {format_time(start)} to {format_time(end)}")
        st.caption("Saved experimental predictions. Recent GFS accuracy is unverified. "
                   "Forecast revisions compare predictions and do not measure accuracy.")


def shap_label(key):
    names = {
        "temperature_c": "Temperature", "humidity_pct": "Humidity",
        "precipitation_mm": "Precipitation", "rain_mm": "Rain",
        "wind_speed_ms": "Wind speed", "us_aqi": "US AQI",
        "pm2_5_ug_m3": "PM2.5", "pm10_ug_m3": "PM10", "uv_index": "UV index",
        "wind_direction_sin": "Wind direction (sin)", "wind_direction_cos": "Wind direction (cos)",
        "wind_calm": "Calm wind",
    }
    for prefix, label in names.items():
        if key.startswith(prefix + "_"):
            suffix = key[len(prefix) + 1:]
            if suffix == "current":
                return label + " at forecast start"
            for tag, text in (("lag_", "{} earlier"), ("mean_previous_", "{} average"),
                              ("std_previous_", "{} variability"), ("change_", "{} change")):
                if suffix.startswith(tag):
                    return label + " · " + text.format(suffix[len(tag):])
    for tag, label in (("hour", "Time of day"), ("weekday", "Day of week"), ("year", "Season")):
        if key in (tag + "_sin", tag + "_cos"):
            return f"{label} ({key.split('_')[-1]})"
    return key.replace("_", " ")


def ridge_explanations():
    st.title("Karachi · SHAP explanations")
    st.caption("Explore a historical Ridge prediction. The forecast selected in the sidebar "
               "doesn’t change this example and may use a different model.")
    path = BASE_DIR / "ridge_shap.json"
    if not path.is_file():
        st.info("Historical Ridge explanations have not been published yet.")
        return
    report = json.loads(path.read_text(encoding="utf-8"))
    labels = {
        "temperature_c": "Temperature (°C)", "us_aqi": "US AQI",
        "humidity_pct": "Humidity (%)", "wind_speed_ms": "Wind speed (m/s)",
        "precipitation_mm": "Precipitation (mm)", "uv_index": "UV index",
    }
    left, right = st.columns(2)
    metric = left.selectbox("Weather or air quality", list(labels), format_func=labels.get)
    horizon = right.slider("Hours ahead", 1, 24, 24)
    data = report["metrics"][metric][horizon - 1]
    origin = pd.Timestamp(report["origin"]).tz_convert("Asia/Karachi")
    target = origin + pd.Timedelta(hours=horizon)
    st.caption(f"From {origin:%d %b %Y, %H:%M} to {target:%d %b %Y, %H:%M} PKT")
    units = dict(temperature_c="°C", us_aqi="AQI points", humidity_pct="percentage points",
                 wind_speed_ms="m/s", precipitation_mm="mm", uv_index="UV units")
    unit = units[metric]
    shift = sum(data["contributions"])
    a, b, c = st.columns(3)
    a.metric("Starting value", f"{data['base']:.4f}")
    b.metric("Combined effect", f"{shift:+.4f}")
    c.metric("Ridge prediction", f"{data['raw']:.4f}")
    if abs(data["raw"] - data["bounded"]) > 1e-8:
        st.info(f"After limits, the value is {data['bounded']:.4f}. SHAP explains the value before limits.")
    frame = pd.DataFrame({"Input": list(map(shap_label, report["features"])),
                          "Feature": report["features"], "Signed SHAP": data["contributions"],
                          "Mean absolute SHAP": data["importance"]})
    view = st.radio("What do you want to understand?", ["This prediction", "Overall patterns"],
                    horizontal=True)
    local = view == "This prediction"
    column = "Signed SHAP" if local else "Mean absolute SHAP"
    top = frame.sort_values(column, key=lambda values: values.abs()).tail(10)
    best = top.iloc[-1]
    if local:
        effect = best[column]
        if effect:
            verb = "raised" if effect > 0 else "lowered"
            st.write(f"**{best['Input']}** had the largest individual effect. "
                     f"It {verb} the prediction by {abs(effect):.4f} {unit}.")
        st.caption("Blue bars raise the prediction. Orange bars lower it. "
                   "The combined effect above includes all inputs. The chart shows the top 10.")
    else:
        st.write(f"**{best['Input']}** had the largest average impact across "
                 f"{report['count']:,} historical predictions at this forecast horizon.")
        st.caption(f"{report['start'][:10]} through {report['origin'][:10]} UTC · "
                   "Longer bars mean a larger average effect in either direction.")
    axis = "Change" if local else "Average absolute change"
    chart = px.bar(top, x=column, y="Input", orientation="h", labels={column: f"{axis} ({unit})"})
    chart.update_traces(marker_color=["#cc6429" if v < 0 else "#2465a6" for v in top[column]])
    chart.update_layout(yaxis_title=None, height=390, margin=dict(t=10, b=10))
    st.plotly_chart(chart, use_container_width=True)
    with st.expander("All inputs and SHAP calculation"):
        st.caption("Historical Ridge model · " + report["run"])
        st.write("The starting value is the model’s prediction at the training means. "
                 "Adding all signed SHAP values gives the raw prediction. "
                 "Mean absolute SHAP measures average impact across validation examples.")
        st.write("Exact interventional SHAP for linear Ridge uses the fitted coefficient times "
                 "each standardized feature’s deviation from its training mean. Correlated "
                 "inputs are treated independently. Contributions describe model behavior, "
                 "not causal effects.")
        st.dataframe(frame.sort_values("Mean absolute SHAP", ascending=False), hide_index=True)


def karachi_overview(frame, log, archived, source_name):
    from weather_summary import coverage

    now = pd.Timestamp.now(tz="UTC")
    issued = pd.Timestamp(log["generated_at_utc"])
    if issued > now:
        raise ValueError("Forecast generation time is in the future.")
    start, end, left, extra = coverage(frame, now)
    split = len(frame) - extra
    st.title("Karachi · 24-hour forecast")
    st.write(f"**{format_time(start)} → {format_time(end)}**")
    st.caption(f"{source_name} · Generated {format_time(issued)} · {left} full hours remaining")
    if now >= end:
        st.warning("This saved forecast has ended.")
    elif archived:
        st.info("You are viewing a saved run from the archive or demo.")
    elif now - issued > pd.Timedelta(hours=3):
        st.warning("This forecast is over three hours old. A newer run has yet to appear here.")
    st.caption("Experimental forecast. Accuracy with GFS inputs is unverified. "
               "Values are predictions, not observations or official warnings.")
    if "source" in frame and frame.source.eq("Extended models").any():
        st.info(window_label({"method": "direct_ridge_logistic_v1",
                              "tail": frame[frame.source == "Extended models"]}))
    if extra:
        st.info(f"{split} model hours + {extra} seven-day estimates. Summaries include both. "
                "Estimates are excluded from hazard checks and model scores.")
    elif "source" not in frame:
        st.caption("Original forecast window. Some hours may precede the issue time.")

    hourly_overview(frame, extra, f"karachi_{issued:%Y%m%d_%H%M}_UTC.csv")
    with st.expander("Forecast timing and sources"):
        st.write("Input cutoff", format_time(log["input_cutoff_utc"]))
        st.caption("Refresh reloads the saved forecast. Scores use the original model horizons.")
        if extra:
            st.write("Supplemental estimates use the same hour over seven days, including rain frequency. "
                     "Their live accuracy is unverified.")


def hourly_overview(frame, extra, filename, demo=False):
    import plotly.graph_objects as go
    from weather_summary import rain_label, hourly_table

    extended = int(frame.source.eq("Extended models").sum()) if "source" in frame else 0
    split = len(frame) - extra - extended

    def peak(key):
        row = frame.iloc[frame[key].argmax()]
        time = row["Time (PKT)"].strftime("%d %b %H:%M")
        return time + (" · estimate" if row.get("source") == "7-day same-hour estimate" else "")

    t, h = frame.temperature_c, frame.humidity_pct
    wind = [bearing(r) for r in frame.to_dict("records")]
    rain = frame.rain_probability.max()
    cards = [
        ("Temperature", f"{t.min():.1f}–{t.max():.1f} °C", "High at " + peak("temperature_c")),
        ("Peak US AQI", f"{frame.us_aqi.max():.1f}", "Peak at " + peak("us_aqi")),
        ("Total precipitation", f"{frame.precipitation_mm.sum():.2f} mm",
         f"Peak hourly rain chance {rain_label(rain)}"),
        ("Humidity", f"{h.min():.0f}–{h.max():.0f}%", "High at " + peak("humidity_pct")),
        ("Peak UV index", f"{frame.uv_index.max():.2f}", "Peak at " + peak("uv_index")),
        ("Peak wind speed", f"{frame.wind_speed_ms.max():.1f} m/s",
         "Direction at peak · " + wind[frame.wind_speed_ms.argmax()]),
    ]
    for offset in (0, 3):
        for col, (title, value, detail) in zip(st.columns(3), cards[offset:offset+3]):
            col.metric(title, value)
            col.caption(detail)

    selected = st.selectbox("Hourly forecast · select a metric", list(METRICS))
    key, label = METRICS[selected]
    y = frame[key] * (100 if key == "rain_probability" else 1)
    x = frame["Time (PKT)"]
    chart = go.Figure()
    for first, stop, name, color in [
        (0, split, "Historical replay" if demo else "Selected models", "#1D64BC"),
        (split, 24, "Extended models" if extended else "7-day estimate", "#B45309"),
    ]:
        if first == stop:
            continue
        args = dict(x=x.iloc[first:stop].tolist(), y=y.iloc[first:stop].tolist(),
                    name=name, marker_color=color)
        if key == "precipitation_mm":
            chart.add_bar(**args)
        else:
            chart.add_scatter(**args, mode="lines+markers", line_color=color,
                              line_dash="dash" if first else "solid",
                              marker_symbol="diamond" if first else "circle")
    style_chart(chart, label)
    chart.update_layout(height=350, showlegend=bool(extra or extended), legend=dict(orientation="h", y=1.12),
                        margin=dict(t=45), xaxis_title="Hour ending (PKT)")
    chart.update_xaxes(tickformat="%H:%M<br>%d %b", nticks=7)
    if key in ("humidity_pct", "rain_probability"):
        chart.update_yaxes(range=[0, 100])
    elif key != "temperature_c":
        chart.update_yaxes(rangemode="tozero")
    st.plotly_chart(chart, width="stretch")
    if key == "rain_probability":
        st.caption("Each probability covers one hour. Calibration remains unverified.")
    if key == "us_aqi":
        st.caption("AQI uses model estimates rather than station observations.")
    st.write(wind_summary(frame))
    table = hourly_table(frame, wind)
    if demo:
        table["Source"] = "Historical replay"
    with st.expander("All 24 hours · weather, air quality and wind direction"):
        st.caption("Times mark interval ends. Wind bearings show where wind comes from, clockwise from north.")
        st.dataframe(table, hide_index=True, width="stretch")
        st.download_button("Download hourly CSV", table.to_csv(index=False).encode("utf-8-sig"),
                           file_name=filename, mime="text/csv")


def main():
    st.set_page_config(page_title="AgentWeather | Karachi", layout="wide")
    st.markdown(
        """
        <style>
        .stApp, [data-testid="stHeader"] {
            background-color: #F5F7FB; color: #172B4D;
        }
        [data-testid="stSidebar"] { background-color: #EAF0F8; }
        [data-testid="stMetric"] {
            background-color: white; border: 1px solid #DCE5F0;
            border-radius: 12px; padding: 18px; margin-bottom: 12px;
        }
        [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {
            color: #172B4D;
        }
        h1, h2, h3 { color: #122746 !important; }
        .block-container { padding-top: 2.5rem; max-width: 1250px; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.title("AgentWeather")
    mode = st.sidebar.radio(
        "Data view", ["Historical demo", "Experimental recent inputs"], index=1
    )
    page = st.sidebar.radio(
        "Explore",
        [
            "Weather Overview",
            "Alerts and Report",
            "Agent Activity",
            "Model Performance",
            "SHAP Explanations",
            "Historical Analysis",
        ],
    )
    st.sidebar.button("Refresh displayed results")
    st.sidebar.caption(
        "Displays published forecast files. GitHub runs the models separately. "
        "Refreshing this page does not generate a forecast."
    )

    compact = page in ("Weather Overview", "Alerts and Report", "Agent Activity", "Model Performance") and mode == "Experimental recent inputs"
    demo_compact = mode == "Historical demo" and page in (
        "Weather Overview", "Alerts and Report", "Agent Activity", "Model Performance"
    )
    if not demo_compact and not compact and page not in ("SHAP Explanations", "Historical Analysis"):
        st.title("AgentWeather")
        st.caption("Weather and air-quality insights for Karachi")

    try:
        if page == "SHAP Explanations":
            ridge_explanations()
            return
        if page == "Historical Analysis":
            historical_analysis()
            return

        if mode == "Historical demo":
            if not demo_compact:
                st.info("Historical demonstration — not today's weather or warnings.")

            if page == "Model Performance":
                historical_performance(demo=True)
                return

            log, frame, alerts, monitoring, report = load_historical()
            if not demo_compact:
                show_period(frame, log["origin_utc"], log["started_at_utc"], False)
            if page == "Agent Activity":
                historical_activity(log, frame, alerts, monitoring)
                return
            if page == "Weather Overview":
                historical_overview(frame, log)
            else:
                historical_report(alerts, report, frame)

            with st.expander("System Status"):
                st.write("Workflow:", log["status"])
                st.write("Input quality passed:", monitoring["quality_passed"])
                st.write("Monitoring:", monitoring["status"])
                st.caption("Input distribution screening is not an accuracy guarantee.")
            return

        if not compact:
            st.warning(
                "Experimental — accuracy with recent GFS inputs is not established. "
                "These predictions are not observed conditions or current warnings."
            )
        if page == "Model Performance":
            st.title("Karachi · Model performance")
            view = st.radio("Evaluation view", ["Drift review", "Alert quality", "Selected forecast", "Historical test"],
                            horizontal=True)
            if view == "Alert quality":
                from quality_view import show
                show(st, BASE_DIR)
                return
            if view == "Drift review":
                render_saved_aqi_review()
                return
            if view == "Historical test":
                historical_performance()
                return

        runs = list_experimental_runs()
        if not runs:
            st.info(
                "No successful experimental pipeline run was found. "
                "Run python run_experimental_pipeline.py in your terminal."
            )
            return

        latest_run = runs[0]
        run_dir = st.sidebar.selectbox(
            "Forecast date and time",
            runs,
            index=0,
            format_func=lambda path: forecast_label(path, latest_run),
            help="Dates show when forecasts were generated in Pakistan time. "
            "Saved forecasts are available before scoring. Choose an evaluated archive for scores.",
        )
        archived = run_dir != latest_run or run_dir.parent != CLOUD_DIR
        log, frame = load_experimental(run_dir)
        if page == "Model Performance":
            st.caption(("Archive or demo" if archived else "Published forecast") +
                       " · Generated " + format_time(log["generated_at_utc"]) +
                       " · Input cutoff " + format_time(log["input_cutoff_utc"]))
            st.caption("Scores use the original model horizons and exclude supplemental estimates. "
                       "Recent GFS accuracy remains unverified. R² is available under Historical test.")
            experimental_performance(run_dir)
            return
        if "display_extra_estimates" in log and run_dir.parent in (CLOUD_DIR, HISTORY_DIR):
            saved_window = load_saved_report(run_dir)
            if not saved_window:
                raise ValueError("Future interval metadata is missing.")
            window = saved_window[1]["future_window"]
            frame = prepare_display(restore_window(
                frame, window, log["input_cutoff_utc"], log["generated_at_utc"]))
        if compact:
            source_name = ("Published forecast" if run_dir.parent == CLOUD_DIR else
                           "Saved forecast" if run_dir.parent == HISTORY_DIR else
                           "Evaluated archive" if run_dir.parent == EVALUATED_DIR else "Bundled demo")
            if page == "Weather Overview":
                karachi_overview(frame, log, archived, source_name)
            elif page == "Agent Activity":
                run_activity(log, frame, run_dir, archived, source_name)
            else:
                alerts_header(frame, log, archived, source_name)
        else:
            if "display_extra_estimates" in log and run_dir.parent in (CLOUD_DIR, HISTORY_DIR):
                st.info(window_label(window))
                remaining = int(((frame.valid_time_utc - pd.Timedelta(hours=1))
                                 >= pd.Timestamp.now(tz="UTC")).sum())
                st.caption(f"24 complete intervals at generation. Times mark interval ends. "
                           f"{remaining} full intervals remain as of this page refresh. "
                           "Model performance uses the original cutoff horizons.")
            else:
                st.caption("Original model horizons from the input cutoff. Some intervals "
                           "may have started before generation.")
            if run_dir.parent == CLOUD_DIR:
                st.caption("Source: published cloud workflow output.")
            elif run_dir.parent == HISTORY_DIR:
                st.caption("Source: saved cloud forecast.")
            elif run_dir.parent == EVALUATED_DIR:
                st.caption("Source: evaluated cloud forecast archive.")
            else:
                st.info("Bundled demonstration run; this is not the latest cloud feed.")
            show_period(
                frame, log["input_cutoff_utc"], log["generated_at_utc"], True,
                archived=archived,
            )

        if page == "Alerts and Report":
            experimental_report(frame, run_dir)
        elif not compact:
            experimental_performance(run_dir)

        with st.expander("System Status"):
            st.write("Workflow:", log["status"])
            st.write("Forecast rows:", len(frame))
            st.write("Recent weather inputs:", "GFS Global")
            st.write("Older weather history:", "ERA5")
            st.write("Air-quality inputs:", "CAMS Global")
            st.write(
                "Weather-source transition:",
                format_time(log["source_transition_utc"]),
            )
            st.caption(
                "Serving models are not automatically replaced. External "
                "notifications are disabled. Daily candidate training runs separately."
            )

    except ERRORS as error:
        st.error(f"Saved results could not be displayed: {error}")


if __name__ == "__main__":
    main()
