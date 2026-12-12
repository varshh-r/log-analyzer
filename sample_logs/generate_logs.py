"""Generate a simulated server log containing a realistic incident."""
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)  # reproducible output

HOSTS = ["web-01", "web-02", "api-gw-01", "db-prod-01"]
NORMAL = [
    ("INFO", "request completed in {} ms"),
    ("INFO", "health check ok"),
    ("DEBUG", "cache hit ratio {}%"),
    ("WARN", "memory usage at {}%"),
]

start = datetime(2026, 12, 7, 10, 0, 0)
rows = []  # (timestamp, line)


def add(ts, level, host, msg):
    rows.append((ts, f"{ts:%Y-%m-%d %H:%M:%S} [{level}] {host} {msg}"))


# 1. Normal background traffic
for i in range(300):
    ts = start + timedelta(seconds=i * 5 + random.randint(0, 4))
    level, template = random.choice(NORMAL)
    add(ts, level, random.choice(HOSTS), template.format(random.randint(20, 95)))

# 2. Incident: DB connection timeouts burst (threshold breach + repeated error)
burst = start + timedelta(minutes=15)
for i in range(8):
    add(burst + timedelta(seconds=i * 25), "ERROR", "db-prod-01",
        f"connection timeout to payments-db after 30s (retry {i + 1})")

# 3. A one-off critical event
add(start + timedelta(minutes=22), "CRITICAL", "web-02", "disk usage 98% on /var/log")

# 4. Sporadic low-level errors (should NOT trigger anything)
add(start + timedelta(minutes=5), "ERROR", "web-01", "upstream returned 502")
add(start + timedelta(minutes=40), "ERROR", "api-gw-01", "TLS handshake failed")

rows.sort(key=lambda r: r[0])
lines = [line for _, line in rows]

# 5. Malformed lines to prove error handling works
lines.insert(10, "this line is garbage")
lines.insert(50, "")
lines.insert(90, "2026-13-45 99:99:99 [ERROR] bad-timestamp host oops")

out = Path(__file__).parent / "server.log"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote {len(lines)} lines to {out}")