# Log/Alert Analyzer

A Python CLI tool that parses server logs, detects incident patterns, and produces
a summary report or a mock alert.

## The Problem

In a Technical Operations Center, analysts manually scan logs and dashboards during
incidents. Repeated errors and error bursts are easy to miss in thousands of lines.
This tool automates that first-pass triage.

## What It Does

- Parses structured log lines and safely skips malformed ones
- Detects **repeated errors** (same error on the same host N times, with digits normalized)
- Detects **threshold breaches** (>= X errors per host within a sliding time window)
- Flags **CRITICAL** events
- Prints a summary report and optionally sends a **mock alert** (JSON payload)
- Returns exit codes (0 = OK, 1 = issues found, 2 = tool error) for use in scripts

## Project Structure

```
.
./.gitignore
./log_analyzer
./log_analyzer/__init__.py
./log_analyzer/__main__.py
./log_analyzer/alerts.py
./log_analyzer/cli.py
./log_analyzer/detectors.py
./log_analyzer/parser.py
./log_analyzer/report.py
./report.txt
./requirements.txt
./sample_logs
./sample_logs/generate_logs.py
./sample_logs/server.log
./sample_output.txt
./tests
./tests/__init__.py
./tests/test_detectors.py
./tests/test_parser.py
```

## Installation

```bash
git clone https://github.com/varshh-r/log-analyzer.git
cd log-analyzer
python -m venv venv

# Mac/Linux
source venv/bin/activate
# Windows (Git Bash)
source venv/Scripts/activate

pip install -r requirements.txt
```

## Usage

Generate the sample log, then run the analyzer:

```bash
python sample_logs/generate_logs.py
python -m log_analyzer sample_logs/server.log --alert
python -m log_analyzer sample_logs/server.log --window 10 --threshold 8 --output report.txt
```

| Option | Default | Description |
|---|---|---|
| `--window` | 5 | Sliding window in minutes |
| `--threshold` | 5 | Errors per window that count as a breach |
| `--min-repeats` | 3 | Repeats before an error is flagged |
| `--alert` | off | Send a mock alert when issues are found |
| `--output` | none | Save the report to a file |

### Exit codes

| Code | Meaning |
|---|---|
| 0 | No issues found |
| 1 | Issues found (warning or critical) |
| 2 | Tool error (missing file, no valid entries, etc.) |

## Sample Output

```
================================================================
LOG ANALYSIS REPORT
================================================================
Source file   : sample_logs/server.log
Parsed lines  : 311 (malformed skipped: 2)
Time range    : 2026-12-07 10:00:00 -> 2026-12-07 10:40:00
Level counts  : CRITICAL=1, DEBUG=84, ERROR=10, INFO=144, WARN=72
Overall status: CRITICAL

--- Threshold breaches ---
[!] db-prod-01: 8 errors within 5 min (window starting 2026-12-07 10:15:00)

--- Repeated errors ---
[x8] db-prod-01: connection timeout to payments-db after Ns (retry N)

--- Critical events ---
2026-12-07 10:22:00 web-02: disk usage 98% on /var/log
================================================================

[MOCK ALERT] Would POST to https://alerts.example.com/api/v1/incidents
{
  "timestamp": "2026-12-19T14:15:48",
  "severity": "CRITICAL",
  "summary": "Log analysis detected CRITICAL condition",
  "details": [
    "db-prod-01: 8 errors in 5 min",
    "db-prod-01: 'connection timeout to payments-db after Ns (retry N)' x8"
  ]
}

```

## How It Works

1. `parser.py` converts raw lines into `LogEntry` objects using a regex
2. `detectors.py` applies repeated-error and sliding-window logic
3. `report.py` and `alerts.py` format the results as a report or JSON alert
4. `cli.py` ties it together with argument validation and error handling

## Running Tests

```bash
python -m pytest -v
```

## Design Decisions

- Sliding window (not fixed buckets), so bursts that cross a boundary aren't missed
- Message normalization groups errors that differ only by numbers
- Malformed lines are counted and skipped instead of crashing the run
- Exit codes make it usable in cron jobs and CI pipelines

## Future Improvements

- YAML config file for rules per host or service
- Real alert integrations (Slack webhook, email)
- Support for syslog and JSON log formats
- Streaming mode (like `tail -f`)