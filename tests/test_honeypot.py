import json

import paramiko

from src import honeypot, logger


def test_ssh_authentication_is_rejected_without_logging_password(
    tmp_path, monkeypatch
):
    log_file = tmp_path / "attempts.jsonl"
    monkeypatch.setattr(logger, "LOG_DIR", str(tmp_path))
    monkeypatch.setattr(logger, "LOG_FILE", str(log_file))

    server = honeypot.HoneypotSSHServer("127.0.0.1", 2222)
    result = server.check_auth_password("test-user", "secret-password")

    assert result == paramiko.AUTH_FAILED
    content = log_file.read_text(encoding="utf-8")
    entry = json.loads(content)
    assert entry["protocol"] == "ssh"
    assert entry["username"] == "test-user"
    assert entry["password_submitted"] is True
    assert "secret-password" not in content


def test_local_cli_records_metadata_without_logging_password(
    tmp_path, monkeypatch, capsys
):
    log_file = tmp_path / "attempts.jsonl"
    monkeypatch.setattr(logger, "LOG_DIR", str(tmp_path))
    monkeypatch.setattr(logger, "LOG_FILE", str(log_file))
    monkeypatch.setattr("builtins.input", lambda prompt: "local-user")
    monkeypatch.setattr(honeypot.getpass, "getpass", lambda prompt: "local-secret")

    honeypot.run_cli()

    content = log_file.read_text(encoding="utf-8")
    entry = json.loads(content)
    assert entry["protocol"] == "local-cli"
    assert entry["username"] == "local-user"
    assert entry["password_submitted"] is True
    assert "local-secret" not in content
    assert "local-secret" not in capsys.readouterr().out
