# Changelog

Notable changes to this project are documented here.

## [v1.0] - 2026-12-08

### Added

- SSH and Telnet honeypot listeners that record login attempts to JSONL logs.
- Statistics and JSON export for protocol counts and the most common source IPs,
  usernames, and submitted passwords.
- A local web dashboard for recent attempts and statistics.
- An opt-in fake shell with predefined responses; it does not execute system
  commands.
- A simulator for generating local demo attempts.
- Docker Compose services for the honeypot and dashboard, sharing logs and
  publishing service ports on the host loopback interface.
- Automated CI checks, unit tests, and architecture/design documentation.

### Security notes

- Submitted credentials are logged in plaintext for the honeypot statistics.
  Use fake credentials only, protect the logs, and keep the services isolated.
- The Docker base image and Python dependencies are not pinned to immutable
  versions or hashes; builds may not be reproducible and remain exposed to
  upstream artifact changes.