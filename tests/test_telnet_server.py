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
