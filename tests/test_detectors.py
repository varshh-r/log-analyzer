from datetime import datetime, timedelta

from log_analyzer.detectors import (
    detect_repeated_errors,
    detect_threshold_breaches,
    normalize,
    overall_severity,
)
from log_analyzer.parser import LogEntry

BASE = datetime(2026, 12, 7, 10, 0, 0)


def make(offset_sec, level="ERROR", host="db-01", msg="timeout retry 1"):
    return LogEntry(BASE + timedelta(seconds=offset_sec), level, host, msg)


def test_normalize_replaces_digits():
    assert normalize("retry 12 after 30s") == "retry N after Ns"


def test_repeated_errors_detected():
    entries = [make(i, msg=f"timeout retry {i}") for i in range(4)]
    result = detect_repeated_errors(entries, min_count=3)
    assert len(result) == 1
    assert result[0].count == 4


def test_repeated_errors_below_min_ignored():
    entries = [make(0), make(1)]
    assert detect_repeated_errors(entries, min_count=3) == []


def test_info_logs_never_flagged():
    entries = [make(i, level="INFO") for i in range(10)]
    assert detect_repeated_errors(entries, min_count=3) == []


def test_threshold_breach_inside_window():
    entries = [make(i * 30) for i in range(6)]  # 6 errors in 2.5 min
    breaches = detect_threshold_breaches(entries, window_minutes=5, threshold=5)
    assert len(breaches) == 1
    assert breaches[0].count == 6


def test_no_breach_when_errors_spread_out():
    entries = [make(i * 600) for i in range(6)]  # one every 10 min
    assert detect_threshold_breaches(entries, window_minutes=5, threshold=5) == []


def test_severity_levels():
    assert overall_severity([make(0, level="INFO")], [], []) == "OK"
    assert overall_severity([make(0, level="CRITICAL")], [], []) == "CRITICAL"
