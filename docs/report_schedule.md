# Karachi weather bulletin schedule

The hourly LangGraph report step checks the previous verified dashboard publication.
It runs the report editor on the first successful publication of each Karachi
calendar day, on a new hazard window or escalation, and when previous state cannot
be verified. An overlapping window for the same condition counts as continuing.
A downgrade alone does not trigger another bulletin. Multiple triggers share one report.

Between bulletins the graph renders the current forecast using the template.
The alert explanation still runs hourly. No notifications are sent.
Inspect report_metadata.json under bulletin for day_pkt, reasons and new_conditions.
An empty reasons list indicates a routine refresh. Recovery can cause extra bulletins
when the prior publication is unavailable, invalid or has the same input cutoff.
This decision uses published files and does not require cloud feature store writes.
