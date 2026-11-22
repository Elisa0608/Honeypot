import os
import socket
import threading

from src.logger import log_attempt

IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240
ECHO = 1
BANNER = b"Ubuntu 20.04.6 LTS\r\n"
MAX_ATTEMPTS = 3
MAX_LINE = 256
TIMEOUT = 30
MAX_CLIENTS = 50
_slots = threading.BoundedSemaphore(MAX_CLIENTS)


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


def handle(conn, addr):
    ip, port = addr[0], addr[1]
    conn.settimeout(TIMEOUT)
    try:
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
            log_attempt("telnet", ip, port, username, password)
            conn.sendall(b"Login incorrect\r\n\r\n")
    except (socket.timeout, OSError):
        pass
    finally:
        conn.close()
        _slots.release()


def run_telnet_honeypot(host=None, port=2323):
    host = host or os.environ.get("HONEYPOT_HOST", "127.0.0.1")
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(20)
    print(f"[*] Telnet honeypot pe {host}:{port}", flush=True)
    while True:
        conn, addr = server.accept()
        if not _slots.acquire(blocking=False):
            conn.close()
            continue
        threading.Thread(target=handle, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    run_telnet_honeypot()
