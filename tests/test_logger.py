import json

from src import logger


def test_log_attempt_writes_one_json_line(tmp_path, monkeypatch):
    monkeypatch.setattr(logger, "LOG_DIR", str(tmp_path))
    monkeypatch.setattr(logger, "LOG_FILE", str(tmp_path / "attempts.jsonl"))
    logger.log_attempt("telnet", "1.2.3.4", 5555, "root", "pa\nss")
    lines = (tmp_path / "attempts.jsonl").read_text().splitlines()
    assert len(lines) == 1
    data = json.loads(lines[0])
    assert data["ip"] == "1.2.3.4"
    assert data["password"] == "pa\nss"
