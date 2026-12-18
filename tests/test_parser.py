from log_analyzer.parser import parse_line, parse_file


def test_parse_valid_line():
    e = parse_line("2026-12-07 10:15:32 [ERROR] db-01 connection timeout")
    assert e.level == "ERROR"
    assert e.host == "db-01"
    assert e.message == "connection timeout"
    assert e.timestamp.minute == 15


def test_parse_garbage_returns_none():
    assert parse_line("not a log line") is None


def test_parse_invalid_date_returns_none():
    assert parse_line("2026-13-45 99:99:99 [ERROR] h msg") is None


def test_parse_file_counts_malformed(tmp_path):
    f = tmp_path / "t.log"
    f.write_text(
        "2026-12-07 10:00:00 [INFO] web-01 ok\n"
        "garbage\n"
        "\n"
        "2026-12-07 10:00:05 [ERROR] web-01 boom\n"
    )
    entries, malformed = parse_file(f)
    assert len(entries) == 2
    assert malformed == 1
