import json
import socket
import threading

from src import logger, telnet_server
from src.telnet_server import ECHO, IAC, WILL, read_line


class FakeSocket:
    def __init__(self, data):
        self.data = bytearray(data)

    def recv(self, size):
        result = self.data[:size]
        del self.data[:size]
        return bytes(result)


def test_read_line_skips_telnet_option_negotiation():
    conn = FakeSocket(b"test" + bytes((IAC, WILL, ECHO)) + b"user\r\n")

    assert read_line(conn) == "testuser"


def test_read_line_returns_none_on_disconnect():
    assert read_line(FakeSocket(b"")) is None


def test_telnet_fake_shell_runs_simulated_command_and_exits(
    tmp_path, monkeypatch
):
    log_file = tmp_path / "attempts.jsonl"
    monkeypatch.setattr(logger, "LOG_DIR", str(tmp_path))
    monkeypatch.setattr(logger, "LOG_FILE", str(log_file))

    client, server = socket.socketpair()
    client.settimeout(2)
    assert telnet_server._slots.acquire(blocking=False)
    worker = threading.Thread(
        target=telnet_server.handle,
        args=(server, ("127.0.0.1", 12345), 2323, True),
    )
    worker.start()

    def receive_until(marker):
        response = bytearray()
        while marker not in response:
            data = client.recv(1024)
            assert data
            response.extend(data)
        return bytes(response)

    try:
        receive_until(b"login: ")
        client.sendall(b"telnet-user\r\n")
        receive_until(b"Password: ")
        client.sendall(b"fake-password\r\n")
        receive_until(b"honeypot$ ")
        client.sendall(b"whoami\r\n")
        command_response = receive_until(b"honeypot$ ")
        assert b"telnet-user" in command_response

        client.sendall(b"exit\r\n")
        assert b"Goodbye." in receive_until(b"Goodbye.")
        assert client.recv(1024) == b""
        worker.join(timeout=2)
        assert not worker.is_alive()

        entry = json.loads(log_file.read_text(encoding="utf-8"))
        assert entry["protocol"] == "telnet"
        assert entry["username"] == "telnet-user"
    finally:
        client.close()
        worker.join(timeout=2)
