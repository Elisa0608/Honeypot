import json

from src import logger


def test_log_attempt_writes_redacted_json_line(tmp_path, monkeypatch, capsys):
    log_file = tmp_path / "attempts.jsonl"
    monkeypatch.setattr(logger, "LOG_DIR", str(tmp_path))
    monkeypatch.setattr(logger, "LOG_FILE", str(log_file))

    result = logger.log_attempt(
        "telnet", "127.0.0.1", 2323, "test-user", "secret-password"
    )

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry == result
    assert entry["protocol"] == "telnet"
    assert entry["ip"] == "127.0.0.1"
    assert entry["port"] == 2323
    assert entry["username"] == "test-user"
    assert entry["password_submitted"] is True
    assert "password" not in entry
    assert "secret-password" not in lines[0]
    assert "secret-password" not in capsys.readouterr().out
