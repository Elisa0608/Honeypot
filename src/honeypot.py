import argparse
import getpass
import logging
import os
import socket
import threading

import paramiko

if __package__:
    from src.fake_shell import run_fake_shell
    from src.logger import log_attempt
    from src.telnet_server import run_telnet_honeypot
else:
    from fake_shell import run_fake_shell
    from logger import log_attempt
    from telnet_server import run_telnet_honeypot

MAX_CLIENTS = 50
_slots = threading.BoundedSemaphore(MAX_CLIENTS)
_logger = logging.getLogger(__name__)


class HoneypotSSHServer(paramiko.ServerInterface):
    def __init__(self, ip, port, fake_shell=False):
        self.ip = ip
        self.port = port
        self.fake_shell = fake_shell

    def check_auth_password(self, username, password):
        log_attempt("ssh", self.ip, self.port, username, password)
        if self.fake_shell:
            self.username = username
            return paramiko.AUTH_SUCCESSFUL
        return paramiko.AUTH_FAILED

    def get_allowed_auths(self, username):
        return "password"

    def check_channel_request(self, kind, chanid):
        if self.fake_shell and kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_channel_pty_request(
        self, channel, term, width, height, pixelwidth, pixelheight, modes
    ):
        return self.fake_shell

    def check_channel_shell_request(self, channel):
        return self.fake_shell

    def check_channel_exec_request(self, channel, command):
        return False


def _channel_line_reader(channel):
    buffer = bytearray()
    skip_lf = False

    def read_line():
        nonlocal skip_lf
        while True:
            data = channel.recv(1)
            if not data:
                return None
            char = data[0]
            if skip_lf:
                skip_lf = False
                if char == 10:
                    continue
            if char in (10, 13):
                skip_lf = char == 13
                line = buffer.decode("utf-8", errors="replace")
                buffer.clear()
                return line
            if char in (8, 127):
                if buffer:
                    buffer.pop()
            elif len(buffer) < 256:
                buffer.append(char)

    return read_line


def _handle_ssh_client(client_sock, addr, host_key, port, fake_shell=False):
    transport = None
    try:
        transport = paramiko.Transport(client_sock)
        transport.add_server_key(host_key)
        transport.banner_timeout = 10
        transport.auth_timeout = 10
        transport.start_server(
            server=HoneypotSSHServer(addr[0], port, fake_shell=fake_shell)
        )
        if fake_shell:
            channel = transport.accept(timeout=30)
            if channel is not None:
                channel.settimeout(30)
                run_fake_shell(
                    _channel_line_reader(channel),
                    lambda text: channel.sendall(text.encode("utf-8")),
                    transport.get_username() or "",
                )
        else:
            transport.join()
    except (paramiko.SSHException, OSError, EOFError) as exc:
        _logger.info("SSH client %s disconnected: %s", addr[0], exc)
    finally:
        try:
            if transport is not None:
                transport.close()
        finally:
            try:
                client_sock.close()
            finally:
                _slots.release()


def run_ssh_honeypot(host=None, port=2222, fake_shell=False):
    host = host or os.environ.get("HONEYPOT_HOST", "127.0.0.1")
    host_key = paramiko.RSAKey.generate(2048)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(20)
        _logger.info("SSH honeypot listening on %s:%s", host, port)

        while True:
            client_sock, addr = server.accept()
            if not _slots.acquire(blocking=False):
                client_sock.close()
                continue
            thread = threading.Thread(
                target=_handle_ssh_client,
                args=(client_sock, addr, host_key, port, fake_shell),
                daemon=True,
            )
            try:
                thread.start()
            except RuntimeError:
                _slots.release()
                client_sock.close()
                raise


def run_cli():
    username = input("Username: ")
    password = getpass.getpass("Password: ")
    log_attempt("local-cli", "127.0.0.1", 0, username, password)


def run_servers(protocol, host, ssh_port, telnet_port, fake_shell=False):
    servers = []
    if protocol in ("ssh", "both"):
        servers.append((run_ssh_honeypot, (host, ssh_port, fake_shell)))
    if protocol in ("telnet", "both"):
        servers.append((run_telnet_honeypot, (host, telnet_port, fake_shell)))

    if len(servers) == 1:
        target, args = servers[0]
        target(*args)
        return

    threads = [
        threading.Thread(target=target, args=args, daemon=True)
        for target, args in servers
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(
        description="Run SSH/Telnet honeypots or record a local test attempt."
    )
    parser.add_argument(
        "--protocol",
        choices=("ssh", "telnet", "both"),
        default="ssh",
        help="protocol to serve (default: ssh)",
    )
    parser.add_argument(
        "--host",
        default=None,
        help="interface to bind (default: 127.0.0.1; HONEYPOT_HOST can override)",
    )
    parser.add_argument("--ssh-port", type=int, default=2222)
    parser.add_argument("--telnet-port", type=int, default=2323)
    parser.add_argument(
        "--fake-shell",
        action="store_true",
        help="offer a limited simulated shell after login (never runs system commands)",
    )
    parser.add_argument(
        "--record",
        action="store_true",
        help="prompt for test credentials and record metadata locally",
    )
    args = parser.parse_args()

    if args.record:
        run_cli()
    else:
        run_servers(
            args.protocol,
            args.host,
            args.ssh_port,
            args.telnet_port,
            fake_shell=args.fake_shell,
        )
