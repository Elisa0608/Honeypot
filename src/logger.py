import json
import os
import threading
from datetime import datetime, timezone

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "attempts.jsonl")
_lock = threading.Lock()


def log_attempt(protocol, ip, port, username, password):
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "protocol": protocol,
        "ip": ip,
        "port": port,
        "username": username,
        "password": password,
    }
    line = json.dumps(entry)
    with _lock:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    print(line, flush=True)
    return entry
