import json

import paramiko

from src import honeypot, logger


def test_ssh_authentication_is_rejected_with_password(
    tmp_path, monkeypatch
):
    log_file = tmp_path / "attempts.jsonl"
    monkeypatch.setattr(logger, "LOG_DIR", str(tmp_path))
    monkeypatch.setattr(logger, "LOG_FILE", str(log_file))

    server = honeypot.HoneypotSSHServer("127.0.0.1", 2222)
    result = server.check_auth_password("test-user", "secret-password")

    assert result == paramiko.AUTH_FAILED
    assert server.check_channel_shell_request(None) is False
    assert server.check_channel_pty_request(None, "xterm", 80, 24, 0, 0, {}) is False
    content = log_file.read_text(encoding="utf-8")
    entry = json.loads(content)
    assert entry["protocol"] == "ssh"
    assert entry["username"] == "test-user"
    assert entry["password_submitted"] is True
    assert "secret-password" in content


def test_ssh_fake_shell_accepts_login_but_disables_exec_requests(
    tmp_path, monkeypatch
):
    log_file = tmp_path / "attempts.jsonl"
    monkeypatch.setattr(logger, "LOG_DIR", str(tmp_path))
    monkeypatch.setattr(logger, "LOG_FILE", str(log_file))

    server = honeypot.HoneypotSSHServer("127.0.0.1", 2222, fake_shell=True)

    assert server.check_auth_password("test-user", "secret-password") == (
        paramiko.AUTH_SUCCESSFUL
    )
    assert server.check_channel_request("session", 1) == paramiko.OPEN_SUCCEEDED
    assert server.check_channel_shell_request(None) is True
    assert server.check_channel_pty_request(None, "xterm", 80, 24, 0, 0, {}) is True
    assert (
        server.check_channel_request("direct-tcpip", 1)
        == paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED
    )
    assert server.check_channel_exec_request(None, b"whoami") is False
    assert "secret-password" in log_file.read_text(encoding="utf-8")


def test_local_cli_records_metadata_with_password(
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
    assert "local-secret" in content
    assert "local-secret" in capsys.readouterr().out
