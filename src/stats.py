import json
import os
from collections import Counter

from src import logger

EXPORT_FILE = os.path.join("logs", "export.json")


def load_attempts(path=None):
    path = path or logger.LOG_FILE
    attempts = []
    if not os.path.exists(path):
        return attempts
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                attempts.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return attempts


def _top(attempts, key, n):
    counter = Counter(a[key] for a in attempts if a.get(key))
    return [{key: value, "count": count} for value, count in counter.most_common(n)]


def top_ips(attempts, n=10):
    return _top(attempts, "ip", n)


def top_passwords(attempts, n=10):
    return _top(attempts, "password", n)


def top_usernames(attempts, n=10):
    return _top(attempts, "username", n)


def summary(attempts, n=10):
    return {
        "total_attempts": len(attempts),
        "by_protocol": dict(Counter(a.get("protocol", "?") for a in attempts)),
        "top_ips": top_ips(attempts, n),
        "top_passwords": top_passwords(attempts, n),
        "top_usernames": top_usernames(attempts, n),
    }


def export_json(out_path=EXPORT_FILE, log_path=None, n=10):
    attempts = load_attempts(log_path)
    data = {"summary": summary(attempts, n), "attempts": attempts}
    folder = os.path.dirname(out_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return out_path


if __name__ == "__main__":
    print(f"Exported to {export_json()}")
