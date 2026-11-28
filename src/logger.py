import json
import os
import threading
from datetime import UTC, datetime

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "attempts.jsonl")
_lock = threading.Lock()


def log_attempt(protocol, ip, port, username, password=None):
    entry = {
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "protocol": protocol,
        "ip": ip,
        "port": port,
        "username": username,
        "password": password,
        "password_submitted": password is not None,
    }
    line = json.dumps(entry)
    with _lock:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as log_file:
            log_file.write(line + "\n")
    print(line, flush=True)
    return entry
