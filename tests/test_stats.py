import json

from src import stats


def _write_log(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(row) + "\n" for row in rows)
        f.write("not json\n\n")


ROWS = [
    {"protocol": "ssh", "ip": "1.1.1.1", "username": "root", "password": "123456"},
    {"protocol": "telnet", "ip": "1.1.1.1", "username": "admin", "password": "123456"},
    {"protocol": "telnet", "ip": "2.2.2.2", "username": "root", "password": "admin"},
]


def test_summary_counts_and_ordering(tmp_path):
    log = tmp_path / "attempts.jsonl"
    _write_log(log, ROWS)
    attempts = stats.load_attempts(str(log))
    assert len(attempts) == 3  # linia invalidă e ignorată
    data = stats.summary(attempts)
    assert data["total_attempts"] == 3
    assert data["top_ips"][0] == {"ip": "1.1.1.1", "count": 2}
    assert data["top_passwords"][0] == {"password": "123456", "count": 2}
    assert data["by_protocol"] == {"ssh": 1, "telnet": 2}


def test_export_json_writes_valid_file(tmp_path):
    log = tmp_path / "attempts.jsonl"
    _write_log(log, ROWS)
    out = tmp_path / "export.json"
    stats.export_json(str(out), str(log))
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["summary"]["total_attempts"] == 3
    assert len(data["attempts"]) == 3


def test_missing_log_returns_empty(tmp_path):
    assert stats.load_attempts(str(tmp_path / "nope.jsonl")) == []
