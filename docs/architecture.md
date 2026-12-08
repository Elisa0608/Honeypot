# Architecture and design

## Purpose and scope

The project is a small, controlled-lab honeypot for observing SSH and Telnet
login attempts. It records the submitted username and password, then either
rejects the attempt or, when explicitly enabled, accepts it into a limited
simulated shell.

The shell is intentionally not a system shell: it returns fixed responses for
the commands `help`, `ls`, `whoami`, `uname`, and `exit`. It does not launch
processes, execute operating-system commands, or provide a general-purpose
terminal.

## Component overview

```text
 SSH client                       Telnet client
     |                                  |
     v                                  v
 Paramiko SSH listener          Telnet TCP listener
     |                                  |
     +-------- authentication attempt -+
                       |
                       v
                 Shared logger
                       |
                       v
             logs/attempts.jsonl
                  /          \
                 v            v
        Statistics/export   Flask dashboard

 Local attack simulator --connects to--> SSH/Telnet listeners
```

### Protocol listeners

- `src/honeypot.py` starts the SSH listener, selects protocols from the command
  line, and coordinates starting both listeners when requested.
- SSH uses Paramiko to implement the SSH protocol. Its generated host key is
  valid for the life of the running listener and is regenerated on restart.
- `src/telnet_server.py` handles Telnet over TCP. Its line reader filters Telnet
  `IAC` option-negotiation bytes before interpreting user input.
- Each protocol listener handles clients in worker threads and limits its own
  concurrent client count.

### Simulated shell

`src/fake_shell.py` contains the shared fixed-command behavior used by SSH and
Telnet. The `--fake-shell` option changes authentication behavior:

- Without the option, submitted credentials are logged and authentication is
  rejected. SSH session channels are denied; Telnet displays a failed-login
  response and permits up to three attempts.
- With the option, any submitted username/password pair is logged and accepted
  for a simulated session. Only the commands listed above produce responses.
  SSH `exec` requests are rejected, so a client cannot ask the server to run a
  command on the host.

There is no real account database: accepting credentials in fake-shell mode is
for honeypot demonstration only and does not authenticate a user.

### Logging, statistics, and dashboard

- `src/logger.py` appends one JSON object per line to
  `logs/attempts.jsonl`. A thread lock protects writes within the process.
- Each record contains a UTC timestamp, protocol, client IP, honeypot port,
  username, submitted password, and a flag indicating whether a password was
  submitted. The serialized record is also printed to standard output.
- `src/stats.py` reads the JSONL file, skips malformed lines, summarizes
  attempts by protocol, and computes the top IPs, usernames, and passwords. It
  can write a full JSON report to `logs/export.json`.
- `src/dashboard.py` serves an HTML dashboard and `/api/stats`. The API returns
  aggregates, recent attempts, and top-password statistics. The recent-attempt
  rows omit passwords, but the top-password aggregate contains password values.

## Attempt data flow

1. A client connects to the selected SSH or Telnet port and submits credentials.
2. The listener passes the protocol, client IP, local honeypot port, username,
   and password to the shared logger.
3. The logger appends the attempt to `logs/attempts.jsonl`.
4. The listener rejects the attempt by default, or starts the simulated shell
   when `--fake-shell` is enabled.
5. Statistics export or the dashboard reads the JSONL file to present
   summaries.

The `scripts/simulate_attacks.py` utility can generate sample attempts against
loopback or private IP addresses for a local demonstration.

## Configuration and deployment

| Setting | Default | Purpose |
| --- | --- | --- |
| SSH port | `2222` | SSH honeypot listener |
| Telnet port | `2323` | Telnet honeypot listener |
| Dashboard port | `5000` | Local Flask dashboard |
| `HONEYPOT_HOST` | `127.0.0.1` | Bind address for SSH and Telnet |
| `DASHBOARD_HOST` | `127.0.0.1` | Bind address for the dashboard |

Run both listeners locally with `python -m src.honeypot --protocol both`. Add
`--fake-shell` only for a controlled demonstration. The Docker image starts the
SSH and Telnet listeners, and the dashboard can be run locally in a separate
process with `python -m src.dashboard`.

Docker Compose starts the honeypot listeners and dashboard as separate
services. Both mount the local `logs/` directory, so the dashboard reads
attempts recorded by the listeners. Compose publishes SSH, Telnet, and
dashboard ports on the host's loopback interface; the dashboard is available
at `http://127.0.0.1:5000`.

## Security assumptions and limitations

- This software is for an isolated, authorized lab. The listeners and dashboard
  should not be exposed to the public internet.
- The default local bind address and Docker host loopback port mappings reduce
  accidental exposure. Changing bind addresses or publishing ports changes
  that boundary.
- Submitted passwords are stored and printed in plaintext to support the
  requested top-password statistics. Use fake credentials only; protect and
  never commit or share the log, JSON export, or dashboard output.
- Telnet does not encrypt traffic. Use it only in a controlled environment.
- The simulated shell is a fixed-response demonstration and must not be
  described as a real or secure interactive shell.
- The Flask dashboard is intended for local demonstration, not production
  deployment or access by untrusted users.

## Verification

The test suite covers authentication/logging behavior, the fake shell, Telnet
line handling, statistics/export, the dashboard API, and simulator target
validation. CI runs `ruff check .` and `python -m pytest` for pushes to `main`
and pull requests. Container startup should also be checked with Docker when
available; the Python test suite does not build or run the Docker image.
