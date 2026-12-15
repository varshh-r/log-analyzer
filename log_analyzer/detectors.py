"""Pattern and threshold detection over parsed log entries."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

from log_analyzer.parser import LogEntry

ERROR_LEVELS = {"ERROR", "CRITICAL"}


@dataclass(frozen=True)
class RepeatedError:
    host: str
    pattern: str
    count: int


@dataclass(frozen=True)
class Breach:
    host: str
    count: int
    window_start: datetime
    window_minutes: int


def normalize(message: str) -> str:
    """Replace digit runs with N so 'retry 1' and 'retry 2' match."""
    return re.sub(r"\d+", "N", message)


def detect_repeated_errors(
    entries: list[LogEntry], min_count: int = 3
) -> list[RepeatedError]:
    counter: Counter[tuple[str, str]] = Counter()
    for e in entries:
        if e.level in ERROR_LEVELS:
            counter[(e.host, normalize(e.message))] += 1
    results = [
        RepeatedError(host, pattern, n)
        for (host, pattern), n in counter.items()
        if n >= min_count
    ]
    return sorted(results, key=lambda r: r.count, reverse=True)


def detect_threshold_breaches(
    entries: list[LogEntry], window_minutes: int = 5, threshold: int = 5
) -> list[Breach]:
    """Find hosts with >= threshold errors inside any sliding window."""
    by_host: dict[str, list[datetime]] = defaultdict(list)
    for e in entries:
        if e.level in ERROR_LEVELS:
            by_host[e.host].append(e.timestamp)

    window = timedelta(minutes=window_minutes)
    breaches: list[Breach] = []
    for host, times in by_host.items():
        times.sort()
        start = 0
        peak, peak_start = 0, times[0]
        for end, t in enumerate(times):
            while t - times[start] > window:
                start += 1
            count = end - start + 1
            if count > peak:
                peak, peak_start = count, times[start]
        if peak >= threshold:
            breaches.append(Breach(host, peak, peak_start, window_minutes))
    return sorted(breaches, key=lambda b: b.count, reverse=True)


def overall_severity(
    entries: list[LogEntry],
    repeated: list[RepeatedError],
    breaches: list[Breach],
) -> str:
    if breaches or any(e.level == "CRITICAL" for e in entries):
        return "CRITICAL"
    if repeated:
        return "WARNING"
    return "OK"