# SNAP — Synthetic Critical Security Hunter

**Purpose:** a deep, repeatable security-research workbench for Snapchat-style identity, API and web-application threat models. The executable attack tests in this repository run **only against an in-process synthetic FastAPI application** using fake accounts, fake tenants, fake documents, fake tokens, mock metadata, virtual files and mock financial state.

> **Hard boundary:** this repository does not scan, crawl, fuzz, authenticate to, or send requests to Snapchat or any other production host. It has no live-target mode. No real account, cookie, token, phone number, personal data, or production endpoint is accepted by the runner. Findings are synthetic regression signals and are not evidence of a Snapchat production vulnerability.

## Quick start on Kali

```bash
git clone https://github.com/learnwithjadu-gif/snap.git && cd snap && ./snap run --forever --interval 1800
```

The first run creates `.venv`, installs Python dependencies, executes the local synthetic test suite, and writes persistent reports. It repeats every 30 minutes until `Ctrl-C`. The same command resumes using the SQLite database; it does not forget earlier fingerprints.

Run once, run the hardened control profile, run tests, static-audit this repository, or inspect saved memory:

```bash
./snap run --once --mode vulnerable
./snap run --once --mode hardened
./snap test
./snap audit
./snap status
```

## Synthetic attack coverage

| Case | Simulated weakness | Safety mechanism |
|---|---|---|
| BOLA / IDOR | Cross-tenant private object read | Fake Alice/Bob records only |
| Mass assignment | User self-assigns admin role | In-memory role store |
| OAuth | Unregistered redirect, missing state/PKCE | `.invalid` callback only |
| Password reset | Reusable reset token | Fake reset tokens |
| SSRF | Metadata/internal destination policy bypass | Marker oracle; **no DNS/socket/HTTP request** |
| SQL injection | Query predicate expansion | Ephemeral in-memory SQLite with synthetic rows |
| Path traversal | Traversal to virtual secret | Virtual-file dictionary; no filesystem read |
| Reflected XSS | Unescaped HTML marker | No browser execution |
| CORS | Wildcard origin + credentials | Local ASGI response headers |
| CSRF | Cross-origin state-changing action | Fake balances only |
| Webhook | Missing HMAC/replay defense | Synthetic event IDs and HMAC secret |
| GraphQL | Cross-principal resolver data | Synthetic user records |
| JWT | `alg=none` acceptance | Fabricated unsigned token; no real identity provider |
| Cache poisoning | Untrusted forwarded host | In-memory mock cache |
| Command injection | Shell metacharacter handling | Marker only; **no shell/subprocess execution** |
| XXE | DTD/external-entity handling | Marker only; **no file read/entity resolution** |
| Race condition | Concurrent double-withdraw | Async in-memory state only |

Each case has a vulnerable profile and a hardened control profile. The regression suite expects the vulnerable profile to trigger each marker and the hardened profile to block every marker.

## Research memory and deduplication

- `state/hunter.sqlite3`: run history, event log, stable finding fingerprints, first/last-seen timestamps, sightings and review status.
- `reports/latest.md`: human-readable current-cycle report.
- `reports/latest.json`: structured current-cycle report plus persistent inventory.
- `reports/history.jsonl`: append-only cycle history.
- A repeated fingerprint updates `last_seen` and `sightings`; it is not reported as a new finding.
- Stop with `Ctrl-C`, then rerun the same command. Never delete `state/` if you want history preserved.

## How to use results responsibly

A `critical` label in a test case describes the *synthetic scenario*, not a real-world severity determination. The local report deliberately labels all observations as `synthetic-only`. It is useful for validating the methodology, learning exploit preconditions, testing detection logic and preventing regressions. To establish a real bounty issue, independently reproduce only within the program's current scope and rules, use accounts you own or are explicitly authorized to test, minimize impact, and gather production-specific evidence manually. Never submit the synthetic report as a real finding.

## Architecture

- `src/snap_hunter/lab.py` — intentionally vulnerable/hardened mock API; no outbound network client.
- `src/snap_hunter/probes.py` — isolated attack simulations and evidence oracles.
- `src/snap_hunter/store.py` — SQLite persistence, fingerprints and reports.
- `src/snap_hunter/cli.py` — single-command scheduler, audit and status.
- `tests/` — regression tests for vulnerable and hardened profiles, local SSRF policy checks and persistence/restart deduplication.
- `snap` — one-command Kali bootstrap and runner.

## Optional local static-analysis tools

```bash
./tools/optional-tools.sh
./snap audit
```

Bandit, pip-audit and Semgrep run against this local source/dependency set only.

## Stop / reset

- `Ctrl-C` stops the loop; SQLite history is retained.
- Resume by rerunning the exact same command.
- `./snap reset-lab` removes only local synthetic DB/reports after an explicit typed confirmation. It does not modify source code.

The suite does not require Docker, live accounts, real network access or Snapchat credentials. Python 3.11+ is recommended.
