import logging
import os
import socket
import threading

if __package__:
    from src.fake_shell import run_fake_shell
    from src.logger import log_attempt
else:
    from fake_shell import run_fake_shell
    from logger import log_attempt

IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240
ECHO = 1
BANNER = b"Ubuntu 20.04.6 LTS\r\n"
MAX_ATTEMPTS = 3
MAX_LINE = 256
TIMEOUT = 30
MAX_CLIENTS = 50
_slots = threading.BoundedSemaphore(MAX_CLIENTS)
_logger = logging.getLogger(__name__)


def read_line(conn):
    """Citește o linie, ignorând negocierea Telnet (IAC). None = conexiune închisă."""
    buf = bytearray()
    while True:
        b = conn.recv(1)
        if not b:
            return None
        c = b[0]
        if c == IAC:
            cmd = conn.recv(1)
            if not cmd:
                return None
            if cmd[0] in (DO, DONT, WILL, WONT):
                conn.recv(1)
            elif cmd[0] == SB:
                prev = 0
                while True:
                    x = conn.recv(1)
                    if not x:
                        return None
                    if prev == IAC and x[0] == SE:
                        break
                    prev = x[0]
            continue
        if c in (13, 10):
            if c == 10 and not buf:  # LF după CR
                continue
            return buf.decode("utf-8", errors="replace")
        if c == 0:
            continue
        if len(buf) < MAX_LINE:
            buf.append(c)


def _drain_pending_input(conn):
    conn.settimeout(0.05)
    try:
        while conn.recv(1024):
            pass
    except TimeoutError:
        pass


def handle(conn, addr, port=2323, fake_shell=False):
    try:
        conn.settimeout(TIMEOUT)
        conn.sendall(BANNER)
        for _ in range(MAX_ATTEMPTS):
            conn.sendall(b"login: ")
            username = read_line(conn)
            if username is None:
                return
            conn.sendall(bytes([IAC, WILL, ECHO]) + b"Password: ")
            password = read_line(conn)
            conn.sendall(bytes([IAC, WONT, ECHO]) + b"\r\n")
            if password is None:
                return
            log_attempt("telnet", addr[0], port, username, password)
            if fake_shell:
                run_fake_shell(
                    lambda: read_line(conn),
                    lambda text: conn.sendall(text.encode("utf-8")),
                    username,
                )
                _drain_pending_input(conn)
                return
            conn.sendall(b"Login incorrect\r\n\r\n")
    except OSError as exc:
        _logger.info("Telnet client %s disconnected: %s", addr[0], exc)
    finally:
        try:
            conn.close()
        finally:
            _slots.release()


def run_telnet_honeypot(host=None, port=2323, fake_shell=False):
    host = host or os.environ.get("HONEYPOT_HOST", "127.0.0.1")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(20)
        _logger.info("Telnet honeypot listening on %s:%s", host, port)
        while True:
            conn, addr = server.accept()
            if not _slots.acquire(blocking=False):
                conn.close()
                continue
            thread = threading.Thread(
                target=handle,
                args=(conn, addr, port, fake_shell),
                daemon=True,
            )
            try:
                thread.start()
            except RuntimeError:
                _slots.release()
                conn.close()
                raise


if __name__ == "__main__":
    run_telnet_honeypot()
