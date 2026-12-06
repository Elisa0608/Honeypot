# Honeypot

The project runs limited SSH and Telnet honeypots. They record authentication
attempts and reject logins by default. An optional fake shell is available for
controlled demos.

## Run locally

Install dependencies and run the SSH listener:

```powershell
python -m pip install -r requirements.txt
python -m src.honeypot
```

By default, SSH listens on `127.0.0.1:2222`. To select another protocol:

```powershell
python -m src.honeypot --protocol telnet
python -m src.honeypot --protocol both
```

Telnet listens on port 2323. Use `--host` or set `HONEYPOT_HOST` to change the
interface. Non-loopback binding can expose the service to other machines; only
do this on a network you control.

To start a simulated shell after a login attempt, add `--fake-shell`:

```powershell
python -m src.honeypot --protocol both --fake-shell
```

In this mode, any submitted credentials open a simulated session. It supports
`help`, `ls`, `whoami`, `uname`, and `exit`, and never executes operating-system
commands. Without `--fake-shell`, SSH and Telnet continue to reject all logins.

For a local logging test, run `python -m src.honeypot --record` and enter fake
credentials.

## Logs

Authentication attempts are appended as JSON Lines to `logs/attempts.jsonl`.
Each entry includes the timestamp, protocol, client IP, honeypot port, username,
and the submitted password (also printed to the console). The password is
needed for the top-passwords statistics. Because the log contains plaintext
passwords, `logs/` is git-ignored and must never be exposed outside the lab
network or Docker.

Docker Compose starts both listeners and publishes their ports only on the
host's loopback interface.

## Tests

Run `python -m pytest`.
