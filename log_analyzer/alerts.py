"""Mock alerting: prints the payload that would be sent to a paging/ITSM tool."""
from __future__ import annotations

import json
import sys
from datetime import datetime


def build_alert_payload(severity: str, summary: str, details: list[str]) -> dict:
    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "severity": severity,
        "summary": summary,
        "details": details,
    }


def send_mock_alert(payload: dict, stream=None) -> None:
    stream = stream or sys.stdout
    print("[MOCK ALERT] Would POST to https://alerts.example.com/api/v1/incidents", file=stream)
    print(json.dumps(payload, indent=2), file=stream)