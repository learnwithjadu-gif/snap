# SNAP — Synthetic Critical Security Hunter

SNAP is a deep security-research lab for Snapchat-style identity, API and web-application threat models. **All executable testing is local and synthetic:** fake users, tenants, documents, tokens, mock metadata, virtual files, and mock financial state. It has no production target mode and sends no requests to Snapchat.

## One-command Kali setup and run

```bash
git clone https://github.com/learnwithjadu-gif/snap.git && cd snap && ./bootstrap.sh --forever --interval 1800
```

The bootstrapper verifies and extracts the bundled source into the ignored local `workbench/` folder, creates a Python virtual environment, installs dependencies, runs the regression suite, and starts continuous synthetic research. Press `Ctrl-C` to stop. Run the same command again to resume with the persistent SQLite memory intact. The `workbench/state/` and `workbench/reports/` directories are not in the bundle, so their history survives source refreshes.

Useful modes:

```bash
./bootstrap.sh --once --mode vulnerable
./bootstrap.sh --once --mode hardened
./bootstrap.sh --forever --interval 1800
```

After extraction, local commands are available inside `workbench/`:

- `./workbench/snap test` — regression tests
- `./workbench/snap audit` — static safety and optional dependency/source audit
- `./workbench/snap status` — persistent research memory
- `./workbench/snap reset-lab` — explicitly confirmed deletion of synthetic state and reports

## Synthetic critical-class matrix

| Class | Mock scenario |
|---|---|
| BOLA / IDOR | Cross-tenant private object access |
| Mass assignment | Self-assigned privileged role |
| OAuth | Redirect validation, state and PKCE |
| Password reset | Token replay |
| SSRF | Internal/metadata destination policy (marker only; no network) |
| SQL injection | Predicate expansion against ephemeral in-memory SQLite |
| Path traversal | Virtual filesystem escape (no real file read) |
| Reflected XSS | HTML output encoding (no browser execution) |
| CORS / CSRF | Origin policy and synthetic state-changing action |
| Webhooks | HMAC and replay validation |
| GraphQL | Cross-principal resolver access |
| JWT | Synthetic unsigned-token acceptance |
| Cache poisoning | Untrusted forwarded-host cache key |
| Command injection | Marker only; no shell execution |
| XXE | Marker only; no entity resolution or file read |
| Race condition | Concurrent double-withdraw on fake balances |

Each scenario is tested in a vulnerable profile and a hardened control profile. The test oracle checks both positive and negative behavior. A synthetic “critical” label is not a real-world severity rating or a bounty finding.

## Persistent memory

- `workbench/state/hunter.sqlite3`: cycle history, events, stable finding fingerprints, sightings, first/last-seen time, and triage status.
- `workbench/reports/latest.md`, `latest.json`: current report.
- `workbench/reports/history.jsonl`: append-only run history.
- Repeated fingerprints are updated as known; they are not re-added as new findings.
- Do not delete `workbench/state/` if you want restart continuity.

## Responsible use

This system is intentionally **synthetic-only**. It does not crawl, fuzz, authenticate to, or test Snapchat or any third-party production host. It has no live-target mode. Never submit synthetic findings as real vulnerabilities. A real bounty report needs independent, in-scope reproduction, explicitly authorized accounts, minimal-impact validation, and production-specific evidence gathered manually under the current program rules.

Python 3.11+ recommended. Docker and real accounts are not required.
