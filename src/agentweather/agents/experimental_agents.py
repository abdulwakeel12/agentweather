"""Experimental monitoring, forecasting and reporting with LangGraph."""

import json
from datetime import UTC, datetime
from typing import TypedDict
from src.agentweather.data.paths import PROJECT_ROOT
from src.agentweather.agents.ledger_context import previous_ledger, compare, describe

import numpy as np
import pandas as pd
from langgraph.graph import END, START, StateGraph

from src.agentweather.monitoring.drift_agent import assess_drift
from src.agentweather.agents.groq_editor import arrange_sentences


class AgentState(TypedDict):
    events: list
    shared: dict


def run_agents(history, origin, forecast_fn, run_dir, run_id, publication_dir=None, *, future_window=False, extend=False):
    folder = publication_dir or PROJECT_ROOT / "deployment/cloud_data"
    previous_data = previous_ledger(folder, origin)
    context = {"previous": previous_data}
    events = []

    def save(name, content):
        with (run_dir / name).open("x", encoding="utf-8") as handle:
            json.dump(content, handle, indent=2, allow_nan=False)

    def monitor():
        path = run_dir / "monitoring_input.csv"
        history.to_csv(path, index_label="hour_utc")

        report = assess_drift(path)

        report["mode"] = "experimental_mixed_source"
        report["agent_run_id"] = run_id

        report["limitations"] = [
            item
            for item in report["limitations"]
            if item != "Historical input screening, not live monitoring."
        ] + [
            "Experimental model-input screening, not station observations.",
            "Seasonality and the ERA5-to-GFS change can cause screening flags.",
        ]

        save("monitoring.json", report)

        if not report["quality_passed"]:
            raise ValueError(
                "Input monitoring failed; forecasting stopped."
            )

        context["monitoring"] = report

        flagged = ", ".join(report["flagged_metrics"]) or "none"

        return (
            f"Quality passed; distribution flags: {flagged}. "
            "Continue with fixed models; no retraining."
        )

    def forecast():
        frame = forecast_fn()

        if (
            len(frame) != 24
            or frame["horizon_hours"].tolist() != list(range(1, 25))
        ):
            raise ValueError("Expected 24 ordered forecast horizons.")

        expected = pd.date_range(
            origin + pd.Timedelta(hours=1),
            periods=24,
            freq="h",
        )

        actual = pd.DatetimeIndex(
            pd.to_datetime(frame["valid_time_utc"], utc=True)
        )

        if not actual.equals(expected):
            raise ValueError(
                "Forecast target times do not match horizons."
            )

        origins = pd.to_datetime(
            frame["prediction_time_utc"], utc=True
        )

        if not origins.eq(origin).all():
            raise ValueError(
                "Forecast origin does not match inputs."
            )

        metrics = [
            "temperature_c",
            "humidity_pct",
            "precipitation_mm",
            "wind_speed_ms",
            "us_aqi",
            "uv_index",
            "rain_probability",
        ]

        values = frame[metrics].apply(
            pd.to_numeric, errors="raise"
        )

        if not np.isfinite(values.to_numpy(float)).all():
            raise ValueError("Non-finite forecast values.")

        if (values[metrics[1:]] < 0).any().any():
            raise ValueError("Negative forecast values.")

        if (
            (values["humidity_pct"] > 100).any()
            or (values["rain_probability"] > 1).any()
        ):
            raise ValueError(
                "Humidity or probability exceeds bounds."
            )

        context["raw_forecast"] = frame
        context["forecast"] = frame
        if future_window:
            from deployment.forecast_window import build_window, label, model_window
            builder = model_window if extend else build_window
            display, window = builder(frame, history, origin, datetime.now(UTC))
            context["forecast"] = display
            context["window"] = window
            context["window_note"] = label(window)
            log["forecast_window"] = context["window_note"]
        change = compare(context["previous"], frame)
        context["change"] = change
        log["ledger_comparison"] = change
        print("Ledger handoff:", change, flush=True)
        return "Generated and validated 24 forecast rows. " + describe(change)

    def alert_policy():
        from src.agentweather.agents.hazard_rules import evaluate_hazards

        hazards = evaluate_hazards(context["forecast"])
        context["hazards"] = hazards
        explanation, method = arrange_sentences(
            [
                "Experimental flags use fixed project rules. No notifications are sent.",
                (
                    "Recent-input accuracy and operational alert "
                    "policies are not established."
                ),
                "Rain-probability calibration is not established.",
            ],
            role="alert_policy_explanation",
            run_id=run_id,
            log_path=run_dir / "llm_calls.jsonl",
        )

        context["alert_explanation"] = explanation
        context["alert_editor"] = method

        save(
            "alert_policy.json",
            {
                "agent_run_id": run_id,
                "mode": "experimental_mixed_source",
                "status": "experimental_review",
                "hazards": hazards,
                "ledger_comparison": context.get("change"),
                "thresholds_evaluated": True,
                "explanation": explanation,
                "editor": method,
                "notifications_sent": False,
                "reason": (
                    "Recent-input accuracy and operational alert "
                    "policies are not established."
                ),
            },
        )

        return (
            f"Screened six metrics, {len(hazards['windows'])} flagged windows. No notifications sent. "
            f"Explanation: {method['method']}."
        )

    def dispatch_report():
        from src.agentweather.agents.report_schedule import schedule

        decision = schedule(folder, context["previous"], context["hazards"],
                            datetime.now(UTC).isoformat())
        context["bulletin"] = decision
        report()
        reasons = ", ".join(decision["reasons"])
        return "Issued bulletin for " + reasons if reasons else "Hourly refresh only."

    def report():
        from src.agentweather.agents.hazard_rules import window_summary

        from deployment.wind_display import wind_summary
        frame = context["forecast"]

        first = pd.Timestamp(
            frame["valid_time_utc"].iloc[0]
        ).tz_convert("Asia/Karachi")

        last = pd.Timestamp(
            frame["valid_time_utc"].iloc[-1]
        ).tz_convert("Asia/Karachi")

        def limits(metric):
            return (
                f"{frame[metric].min():.1f}"
                f"–{frame[metric].max():.1f}"
            )

        flagged = (
            ", ".join(context["monitoring"]["flagged_metrics"])
            or "none"
        )

        lines = [
            "# AgentWeather — Experimental Karachi Forecast",
            "",
            "Model estimates, not observations or current warnings.",
            "Accuracy with recent GFS inputs is not established.",
            f"Run: {run_id}",
            (
                f"Hourly interval ends: {first:%d %b %Y, %H:%M} "
                f"to {last:%d %b %Y, %H:%M} PKT."
            ),
            "",
            f"Temperature: {limits('temperature_c')} °C.",
            f"Humidity: {limits('humidity_pct')}%.",
            f"Modelled US AQI: {limits('us_aqi')}.",
            f"Wind speed: {limits('wind_speed_ms')} m/s.",
            f"Highest UV Index: {frame['uv_index'].max():.2f}.",
            (
                "Total predicted precipitation: "
                f"{frame['precipitation_mm'].sum():.2f} mm."
            ),
            (
                "Individual-hour rain probabilities: "
                f"{frame['rain_probability'].min():.1%} to "
                f"{frame['rain_probability'].max():.1%}."
            ),
            "Rain-probability calibration is not established.",
            wind_summary(frame),
            *([context["window_note"], "Forecast revisions compare the original model horizons."]
              if "window_note" in context else []),
            *([describe(context["change"])] if "change" in context else []),
            "",
            "Input monitoring: " + context["monitoring"]["status"],
            f"Flagged metrics: {flagged}",
            (
                "Seasonality and source changes can cause "
                "distribution differences."
            ),
            (
                "Screening does not measure forecast accuracy "
                "or trigger retraining."
            ),
            "Report method: factual template.",
        ]

        # Groq can reorder factual sentences, but cannot rewrite them.
        first_fact = next(
            index
            for index, text in enumerate(lines)
            if text.startswith("Temperature:")
        )

        last_fact = next(
            index
            for index, text in enumerate(lines)
            if text.startswith("Individual-hour rain probabilities:")
        )

        bulletin = context.get("bulletin")
        if bulletin is not None and not bulletin["reasons"]:
            arranged = lines[first_fact:last_fact + 1]
            report_editor = dict(run_id=run_id, method="deterministic_template",
                                 request_sent=False, fallback_reason="hourly_refresh")
        else:
            arranged, report_editor = arrange_sentences(
                lines[first_fact:last_fact + 1],
                role="forecast_report",
                run_id=run_id,
                log_path=run_dir / "llm_calls.jsonl",
            )

        lines[first_fact:last_fact + 1] = arranged

        lines[-1] = (
            "Report method: "
            + report_editor["method"]
            + "; factual sentences rendered by code."
        )

        lines.extend(
            [
                "",
                "### Experimental hazard screening",
                "Project review thresholds only. Check official local advisories.",
                "Rain uses hourly accumulation. Wind uses speed. Times mark flagged forecast hours.",
                *[f"- {window_summary(item)}" for item in context["hazards"]["windows"]],
                "" if context["hazards"]["windows"] else "No project thresholds crossed.",
                "",
                "Alert policy explanation:",
                *context["alert_explanation"],
            ]
        )

        save(
            "report_metadata.json",
            {
                "agent_run_id": run_id,
                "mode": "experimental_mixed_source",
                "report_editor": report_editor,
                "bulletin": bulletin,
                **({"future_window": context["window"]} if "window" in context else {}),
                "alert_editor": context["alert_editor"],
                "hazards": context["hazards"],
                "notifications_sent": False,
                "limitations": [
                    (
                        "LLM orders approved sentences only; "
                        "it does not write free-form prose."
                    ),
                    (
                        "No alert thresholds or deployment decisions "
                        "are delegated to the LLM."
                    ),
                ],
            },
        )

        with (run_dir / "report.md").open(
            "x", encoding="utf-8"
        ) as handle:
            handle.write("\n".join(lines) + "\n")

        return "Saved experimental report."

    def node(name, action):
        def execute(state):
            nonlocal context
            context = dict(state["shared"])
            print(f"Agent step: {name}", flush=True)

            try:
                message = action()
                status = "success"

                if (
                    name == "monitor_inputs"
                    and context["monitoring"]["flagged_metrics"]
                ):
                    status = "warning"

            except Exception as error:
                events.append(
                    {
                        "node": name,
                        "status": "failed",
                        "timestamp_utc": datetime.now(UTC).isoformat(),
                        "message": f"{type(error).__name__}: {error}",
                    }
                )
                raise

            events.append(
                {
                    "node": name,
                    "status": status,
                    "timestamp_utc": datetime.now(UTC).isoformat(),
                    "message": message,
                }
            )

            return {"events": list(events), "shared": dict(context)}

        return execute

    log = {
        "run_id": run_id,
        "mode": "experimental_mixed_source",
        "orchestrator": "langgraph",
        "events": events,
    }

    try:
        graph = StateGraph(AgentState)
        previous = START

        steps = [
            ("monitor_inputs", monitor),
            ("forecast", forecast),
            ("alert_policy", alert_policy),
            ("report", dispatch_report),
        ]

        for name, action in steps:
            graph.add_node(name, node(name, action))
            graph.add_edge(previous, name)
            previous = name

        graph.add_edge(previous, END)
        final = graph.compile().invoke({"events": [], "shared": context})
        context = final["shared"]
        log["status"] = "success"

    except Exception as error:
        log.update(
            status="failed",
            error=f"{type(error).__name__}: {error}",
        )
        save("agent_execution_log.json", log)
        raise

    save("agent_execution_log.json", log)

    return context["raw_forecast"], context["monitoring"], events