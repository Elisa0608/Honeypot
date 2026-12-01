import os

from flask import Flask, jsonify, render_template

from src import stats

app = Flask(__name__)
RECENT_LIMIT = 10


@app.after_request
def add_security_headers(response):
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/stats")
def api_stats():
    attempts = stats.load_attempts()
    data = stats.summary(attempts)
    data["recent"] = [
        {key: attempt.get(key) for key in ("timestamp", "protocol", "ip", "username")}
        for attempt in reversed(attempts[-RECENT_LIMIT:])
    ]
    return jsonify(data)


def run_dashboard(host=None, port=5000):
    host = host or os.environ.get("DASHBOARD_HOST", "127.0.0.1")
    app.run(host=host, port=port)


if __name__ == "__main__":
    run_dashboard()
