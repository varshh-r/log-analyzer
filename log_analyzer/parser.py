"""Parse raw log lines into structured LogEntry objects."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

LOG_PATTERN = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) "
    r"\[(?P<level>[A-Z]+)\] "
    r"(?P<host>[\w.\-]+) "
    r"(?P<msg>.+)$"
)
TS_FORMAT = "%Y-%m-%d %H:%M:%S"


@dataclass(frozen=True)
class LogEntry:
    timestamp: datetime
    level: str
    host: str
    message: str


def parse_line(line: str) -> LogEntry | None:
    """Return a LogEntry, or None if the line is malformed."""
    match = LOG_PATTERN.match(line.strip())
    if not match:
        return None
    try:
        ts = datetime.strptime(match["ts"], TS_FORMAT)
    except ValueError:  # e.g. month 13 which doesnt exist
        return None
    return LogEntry(ts, match["level"], match["host"], match["msg"])


def parse_file(path: str | Path) -> tuple[list[LogEntry], int]:
    """Parse a log file. Returns (entries, malformed_line_count).

    Blank lines are ignored; non-blank unparseable lines are counted.
    Raises FileNotFoundError / PermissionError for the caller to handle.
    """
    entries: list[LogEntry] = []
    malformed = 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.strip():
                continue
            entry = parse_line(line)
            if entry is None:
                malformed += 1
            else:
                entries.append(entry)
    return entries, malformed
