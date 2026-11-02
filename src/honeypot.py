import argparse
import getpass
import os
import socket
import datetime

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "attempts.log")

def log_attempt(ip, username, password):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] IP: {ip} | User: {username} | Pass: {password}\n"
    print(log_line.strip())
    with open(LOG_FILE, "a") as f:
        f.write(log_line)

def run_cli():
    username = input("Username: ")
    password = getpass.getpass("Password: ")
    log_attempt("local CLI", username, password)

def run_ssh_honeypot(host="0.0.0.0", port=2222):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(5)
    print(f"[*] SSH Honeypot pornit pe portul {port}...")

    while True:
        client_sock, addr = server.accept()
        ip = addr[0]
        print(f"[*] Conexiune nouă de la {ip}")

        try:
            # Trimitem un banner SSH fals pt a simula un server real
            client_sock.sendall(b"SSH-2.0-OpenSSH_8.2p1 Ubuntu-4ubuntu0.5\r\n")
            
            # Simulam cererea de utilizator si parola (simplificat pentru MVP)
            client_sock.sendall(b"login: ")
            username = client_sock.recv(1024).decode().strip()
            
            client_sock.sendall(b"password: ")
            password = client_sock.recv(1024).decode().strip()

            # Logam tentativa de autentif.
            log_attempt(ip, username, password)

            # Refuzam mereu autentificarea (comportament de honeypot)
            client_sock.sendall(b"Permission denied, please try again.\r\n")
        except Exception as e:
            print(f"Erore: {e}")
        finally:
            client_sock.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the SSH honeypot or record a local test attempt.")
    parser.add_argument(
        "--record",
        action="store_true",
        help="prompt for test credentials and record them locally without starting the server",
    )
    args = parser.parse_args()

    if args.record:
        run_cli()
    else:
        run_ssh_honeypot()