# SSH/Telnet Honeypot

This project runs fake SSH and Telnet login services for a controlled lab demo.
They record attempted logins and reject authentication by default. An optional
fake shell is available for controlled demos; it never provides a real system
shell.

See [docs/architecture.md](docs/architecture.md) for the architecture,
authentication flows, logging/data flow, deployment notes, and security
limitations.

## Install and run locally

From the repository root, install the dependencies:

```powershell
python -m pip install -r requirements.txt
```

Run SSH (the default), Telnet, or both:

```powershell
python -m src.honeypot
python -m src.honeypot --protocol telnet
python -m src.honeypot --protocol both
```

SSH listens on port `2222` and Telnet on port `2323`. Both bind to
`127.0.0.1` by default. To choose another interface, pass `--host` or set
`HONEYPOT_HOST`. Only bind to a network you control.

### Optional fake shell

To let a connection enter a simulated shell after submitting any username and
password, add `--fake-shell`:

```powershell
python -m src.honeypot --protocol both --fake-shell
```

The fake shell supports `help`, `ls`, `whoami`, `uname`, and `exit`. It returns
predefined responses and never executes commands on the host. Without this
option, both honeypots continue to reject all login attempts. Use fake
credentials only; submitted passwords are logged in plaintext.

For a local test entry that does not start either server:

```powershell
python -m src.honeypot --record
```

Enter fake test credentials only.

## Run a local demo

1. Start both honeypots in one terminal:

   ```powershell
   python -m src.honeypot --protocol both
   ```

2. In another terminal, generate sample login attempts against localhost:

   ```powershell
   python -m scripts.simulate_attacks --host 127.0.0.1 --protocol both --count 10
   ```

The simulator refuses public IP addresses. Use it only against this project or
other systems you own or have explicit permission to test.

## View statistics and export

The statistics module reads `logs/attempts.jsonl` and writes a JSON report to
`logs/export.json`:

```powershell
python -m src.stats
```

The report includes the total attempts, protocol counts, and the most common
source IPs, usernames, and submitted passwords.

## Dashboard

Start the dashboard in a separate terminal:

```powershell
python -m src.dashboard
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The page refreshes its
statistics periodically and shows recent attempts. The dashboard reads the
same local JSONL log.

## Docker

Build and start the honeypot listeners and dashboard:

```powershell
docker compose up --build
```

Compose starts SSH and Telnet and publishes their ports on the host's loopback
interface. The dashboard is available at
[http://127.0.0.1:5000](http://127.0.0.1:5000). Both services share the local
`logs/` directory, so the dashboard displays attempts collected by the
honeypots.

## Logs and safety

Login attempts are appended to `logs/attempts.jsonl`. Each JSONL row contains a
timestamp, protocol, client IP, honeypot port, username, and submitted password.
The row is also printed to the console so the statistics can show commonly
submitted passwords.

**Passwords are stored and displayed in plaintext. Use fake credentials only.**
Keep the honeypot and its logs inside an isolated lab environment, never expose
the services or dashboard to the public internet, and do not commit or share the
logs. The `logs/` directory is excluded from Git.

## Tests and lint

```powershell
python -m pytest
python -m ruff check .
```

## AI usage

We mainly used GitHub Copilot to help guide our work and think through
architecture and project structure decisions, and to assist with debugging.
We reviewed and tested the resulting changes as a team.
