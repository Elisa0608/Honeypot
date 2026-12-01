
import argparse
import ipaddress
import random
import socket
import sys
import time

import paramiko

USERNAMES = ["root", "admin", "user", "pi", "test", "ubuntu", "oracle", "postgres"]
PASSWORDS = [
    "123456",
    "password",
    "admin",
    "root",
    "toor",
    "raspberry",
    "qwerty",
    "letmein",
    "12345678",
    "changeme",
]


def check_target(host):
    ip = ipaddress.ip_address(socket.gethostbyname(host))
    if not (ip.is_loopback or ip.is_private):
        sys.exit(
            f"Refuz: {host} ({ip}) "
        )


def ssh_attempt(host, port, username, password):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            host,
            port=port,
            username=username,
            password=password,
            allow_agent=False,
            look_for_keys=False,
            timeout=5,
        )
        return "accepted"
    except paramiko.AuthenticationException:
        return "rejected"
    except (paramiko.SSHException, OSError) as exc:
        return f"error: {exc}"
    finally:
        client.close()


def read_until(sock, marker):
    data = b""
    while marker not in data.lower():
        chunk = sock.recv(1024)
        if not chunk:
            break
        data += chunk
    return data


def telnet_attempt(host, port, username, password):
    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            read_until(sock, b"login:")
            sock.sendall(username.encode() + b"\r\n")
            read_until(sock, b"password:")
            sock.sendall(password.encode() + b"\r\n")
            reply = read_until(sock, b"incorrect")
    except OSError as exc:
        return f"error: {exc}"
    return "rejected" if b"incorrect" in reply.lower() else "unknown"


def main():
    parser = argparse.ArgumentParser(description="Attack simulator for SSH and Telnet services")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--ssh-port", type=int, default=2222)
    parser.add_argument("--telnet-port", type=int, default=2323)
    parser.add_argument("--protocol", choices=["ssh", "telnet", "both"], default="both")
    parser.add_argument("--count", type=int, default=20, help="număr de încercări")
    parser.add_argument("--delay", type=float, default=0.2, help="pauză între încercări (s)")
    args = parser.parse_args()

    check_target(args.host)
    protocols = ["ssh", "telnet"] if args.protocol == "both" else [args.protocol]
    results = {}

    for i in range(args.count):
        protocol = protocols[i % len(protocols)]
        username = random.choice(USERNAMES)
        password = random.choice(PASSWORDS)
        if protocol == "ssh":
            outcome = ssh_attempt(args.host, args.ssh_port, username, password)
        else:
            outcome = telnet_attempt(args.host, args.telnet_port, username, password)
        print(f"[{i + 1}/{args.count}] {protocol:6} {username}:{password} -> {outcome}")
        results[outcome] = results.get(outcome, 0) + 1
        time.sleep(args.delay)

    print("Rezumat:", results)


if __name__ == "__main__":
    main()
