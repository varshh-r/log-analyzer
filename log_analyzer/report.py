"""Build a human-readable summary report."""
from __future__ import annotations

from collections import Counter

from log_analyzer.detectors import Breach, RepeatedError
from log_analyzer.parser import LogEntry


def build_report(
    source: str,
    entries: list[LogEntry],
    malformed: int,
    repeated: list[RepeatedError],
    breaches: list[Breach],
    severity: str,
) -> str:
    bar = "=" * 64
    out = [bar, "LOG ANALYSIS REPORT", bar]
    out.append(f"Source file   : {source}")
    out.append(f"Parsed lines  : {len(entries)} (malformed skipped: {malformed})")
    first = min(e.timestamp for e in entries)
    last = max(e.timestamp for e in entries)
    out.append(f"Time range    : {first} -> {last}")

    levels = Counter(e.level for e in entries)
    out.append("Level counts  : " + ", ".join(f"{k}={v}" for k, v in sorted(levels.items())))
    out.append(f"Overall status: {severity}")

    out.append("\n--- Threshold breaches ---")
    if breaches:
        for b in breaches:
            out.append(
                f"[!] {b.host}: {b.count} errors within {b.window_minutes} min "
                f"(window starting {b.window_start})"
            )
    else:
        out.append("None")

    out.append("\n--- Repeated errors ---")
    if repeated:
        for r in repeated:
            out.append(f"[x{r.count}] {r.host}: {r.pattern}")
    else:
        out.append("None")

    out.append("\n--- Critical events ---")
    criticals = [e for e in entries if e.level == "CRITICAL"]
    if criticals:
        for e in criticals:
            out.append(f"{e.timestamp} {e.host}: {e.message}")
    else:
        out.append("None")

    out.append(bar)
    return "\n".join(out)