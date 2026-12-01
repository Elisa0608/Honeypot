import json

from src import dashboard, logger

ROWS = [
    {
        "timestamp": "t1",
        "protocol": "ssh",
        "ip": "1.1.1.1",
        "username": "root",
        "password": "123456",
    },
    {
        "timestamp": "t2",
        "protocol": "telnet",
        "ip": "1.1.1.1",
        "username": "<script>",
        "password": "123456",
    },
]


def _client(tmp_path, monkeypatch):
    log = tmp_path / "attempts.jsonl"
    log.write_text("".join(json.dumps(r) + "\n" for r in ROWS), encoding="utf-8")
    monkeypatch.setattr(logger, "LOG_FILE", str(log))
    return dashboard.app.test_client()


def test_api_stats_returns_summary(tmp_path, monkeypatch):
    data = _client(tmp_path, monkeypatch).get("/api/stats").get_json()
    assert data["total_attempts"] == 2
    assert data["top_passwords"][0] == {"password": "123456", "count": 2}
    assert data["recent"][0]["username"] == "<script>"
    assert all("password" not in item for item in data["recent"])


def test_index_page_sets_csp(tmp_path, monkeypatch):
    response = _client(tmp_path, monkeypatch).get("/")
    assert response.status_code == 200
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
