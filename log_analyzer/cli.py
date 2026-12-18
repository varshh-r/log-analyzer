"""Command-line interface."""
from __future__ import annotations

import argparse
import sys

from log_analyzer.alerts import build_alert_payload, send_mock_alert
from log_analyzer.detectors import (
    detect_repeated_errors,
    detect_threshold_breaches,
    overall_severity,
)
from log_analyzer.parser import parse_file
from log_analyzer.report import build_report


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Analyze server logs for incident patterns.")
    p.add_argument("logfile", help="Path to the log file")
    p.add_argument("--window", type=int, default=5, help="Window in minutes (default 5)")
    p.add_argument("--threshold", type=int, default=5, help="Errors per window to breach (default 5)")
    p.add_argument("--min-repeats", type=int, default=3, help="Repeats to flag an error (default 3)")
    p.add_argument("--alert", action="store_true", help="Send a mock alert if issues found")
    p.add_argument("--output", help="Also write the report to this file")
    args = p.parse_args(argv)
    for name in ("window", "threshold", "min_repeats"):
        if getattr(args, name) < 1:
            p.error(f"--{name.replace('_', '-')} must be >= 1")
    return args


def main(argv=None) -> int:
    args = parse_args(argv)

    try:
        entries, malformed = parse_file(args.logfile)
    except FileNotFoundError:
        print(f"error: file not found: {args.logfile}", file=sys.stderr)
        return 2
    except PermissionError:
        print(f"error: permission denied: {args.logfile}", file=sys.stderr)
        return 2
    except IsADirectoryError:
        print(f"error: expected a file, got a directory: {args.logfile}", file=sys.stderr)
        return 2

    if not entries:
        print("error: no valid log entries found in file", file=sys.stderr)
        return 2

    repeated = detect_repeated_errors(entries, args.min_repeats)
    breaches = detect_threshold_breaches(entries, args.window, args.threshold)
    severity = overall_severity(entries, repeated, breaches)

    report = build_report(args.logfile, entries, malformed, repeated, breaches, severity)
    print(report)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(report + "\n")
            print(f"\nReport saved to {args.output}")
        except OSError as exc:
            print(f"warning: could not write report: {exc}", file=sys.stderr)

    if severity != "OK":
        if args.alert:
            details = [f"{b.host}: {b.count} errors in {b.window_minutes} min" for b in breaches]
            details += [f"{r.host}: '{r.pattern}' x{r.count}" for r in repeated]
            payload = build_alert_payload(severity, f"Log analysis detected {severity} condition", details)
            print()
            send_mock_alert(payload)
        return 1
    return 0