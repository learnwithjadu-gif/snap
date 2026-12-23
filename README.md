# SNAP v2 — Deep Synthetic Security Research Engine

A persistent, multi-technique security-research lab for Snapchat-style identity, API, authorization, tenant-isolation and web-application threat models. **Every executable attack test runs only against an in-process synthetic application** with generated users, tenants, objects, tokens, mock metadata, virtual files and fake balances. There is no production-target mode and no request is sent to Snapchat or any third-party host.

## Kali one-command setup and continuous run

```bash
git clone https://github.com/learnwithjadu-gif/snap.git && cd snap && ./bootstrap.sh --forever --interval 5 --budget 5000 --sequences 512
```

The bootstrapper verifies the compressed bundle checksum, safely extracts source into the ignored local `workbench/` folder, creates a Python environment, installs dependencies, runs regression tests, starts the local Atheris parser fuzzer when installed, and begins synthetic differential campaigns. Press `Ctrl-C` to stop. Run the same command again after `git pull` to resume; the SQLite database, reports and native fuzz corpus live outside the source archive and are preserved.

## What a campaign explores

- **5,000 structured mutation cases per cycle** by default, including encoding layers, separators, Unicode, path normalization, JSON shapes, boundary lengths and field-specific grammar.
- **512 stateful workflow sequences per cycle** by default, exploring ordered identity, authorization, token, webhook, GraphQL, cache and transaction interactions.
- **Differential vulnerable-vs-hardened oracles:** a signal is retained only when the intentionally vulnerable mock violates an invariant and the hardened reference blocks it.
- **Authorization matrices:** synthetic principal × object-owner combinations, including anonymous, invalid, low-privileged and cross-tenant cases.
- **Workflow attack graphs:** ordered multi-component chains, not just single endpoints.
- **Concurrency schedules:** race/interleaving tests against in-memory synthetic state.
- **Route and interaction-edge inventory:** records which mock routes and workflow edges have been explored.
- **Hypothesis property tests:** generated edge cases and shrinking for pure parser/policy functions.
- **Atheris coverage-guided fuzzing:** a persistent background fuzzer restricted to pure local parser functions, no network or shell.
- **Delta debugging:** minimizes differential candidates while preserving vulnerable-positive / hardened-negative outcomes; saves original and minimized input hashes.
- **Crash-safe SQLite checkpoints:** generated corpus batches are checkpointed at most every 50 cases.

These numbers describe a configurable local synthetic campaign, not exhaustive enumeration. Theoretical input/state spaces are unbounded; “trillions” of blind combinations are not a meaningful coverage guarantee. Increase the local mutation/sequence budget to explore more combinations, then use novelty and invariant coverage to steer subsequent cycles.

## Synthetic vulnerability matrix

BOLA/IDOR, mass assignment, OAuth state/PKCE/redirect validation, password-reset replay, SSRF policy, SQL predicate manipulation, path traversal, reflected XSS encoding, CORS, CSRF, webhook HMAC/replay, GraphQL cross-principal access, unsigned JWT acceptance, cache poisoning, command-injection markers, XXE markers and concurrent double-withdrawal.

All attack fixtures are intentionally synthetic. SSRF uses a parser/oracle only—no DNS or sockets. Command-injection and XXE cases use marker logic only—no shell execution, entity resolution or filesystem reads. XSS is never browser-executed. Database state is ephemeral in-memory SQLite with fake records.

## Persistent memory and deduplication

- `workbench/state/hunter.sqlite3`: run history, event log, generated input corpus, stable fingerprints, findings, first/last seen, sightings, coverage edges and review status.
- `workbench/state/atheris-corpus/` and `atheris-artifacts/`: persistent local parser-fuzzer corpus and artifacts.
- `workbench/reports/history.jsonl`: append-only campaign history.
- `workbench/reports/latest.md`, `latest.json`: current findings and metrics.
- `workbench/reports/deep-campaign-latest.md`, `.json`: sequence/route/coverage evidence.
- Previously checkpointed inputs are skipped on resume. Duplicate finding fingerprints update last-seen/sightings; they are not counted as new findings.

Do not delete `workbench/state/` or `workbench/reports/` if you want persistent memory. `Ctrl-C` is the normal stop. `./workbench/snap status` shows stored state; `./workbench/snap test` runs the local test suite; `./workbench/snap audit` runs the isolation audit and optional local static tools.

## Useful one-shot and deeper local runs

```bash
./bootstrap.sh --once --budget 5000 --sequences 512
./bootstrap.sh --once --budget 100000 --sequences 10000
```

Budget limits are per local cycle. Python 3.11–3.14 is recommended for Atheris. If optional packages cannot be installed, the runner reports which optional checks are unavailable instead of claiming they passed.

## Read the results correctly

A label such as `critical` describes the synthetic scenario's modeled impact only. **A synthetic candidate is not a Snapchat vulnerability, is not proof of production reachability, and must never be submitted as a real bounty finding.** This lab validates test methodology and detection logic. Any real-world reproduction requires separate manual testing under the current program scope and rules, using accounts and data you are authorized to test.

## Source layout

- `src/snap_hunter/lab.py`: vulnerable/hardened in-process mock API.
- `src/snap_hunter/probes.py`: focused security oracles.
- `src/snap_hunter/campaign.py`: mutation generation, differential checks, authz matrix, attack graph and concurrency schedules.
- `src/snap_hunter/policies.py`: pure local parsers.
- `src/snap_hunter/store.py`: SQLite persistence, corpus checkpoints, dedup and reports.
- `tools/atheris_fuzz.py`: local coverage-guided parser harness.
- `tests/`: regression, differential and property tests.
- `workbench/`: local extracted runtime and persistent state; ignored by Git.

---

## SNAP v4 — Offline Research Runner

A separate v4 offline static-analysis runner is available on the `feature/snap-v4-runner` branch. It accepts sanitized local API contracts, HAR/Postman metadata, and supplied Python/JS/TS source; it has no live-target crawler or exploit executor. It provides a synthetic-only self-test, evidence-backed research leads, semantic contract diffing, SQLite snapshot/triage memory, and Markdown/JSON/SARIF reports.

See [v4/README.md](v4/README.md) and [the one-click GitHub Actions workflow](.github/workflows/snap-v4-runner.yml). SNAP priority scores are not CVSS or exploitability proof; human review remains required.

## Snapchat Passive Asset Intelligence (SNAP v4)

The optional **SNAP v4 — Snapchat Passive Asset Intelligence** workflow uses `crt.sh` first and the SSLMate Cert Spotter API v1 only for failed primary queries. The bounded fallback adapter is [`snapchat-certspotter-fallback.py`](.github/scripts/snapchat-certspotter-fallback.py), tested with mocked responses and fixed to `api.certspotter.com`. It queries public certificate-transparency metadata for the reviewed scope snapshot in [`engagements/snapchat/scope.json`](engagements/snapchat/scope.json), then writes a priority-ranked candidate hostname inventory. It does not resolve or contact discovered hosts, scan ports, crawl applications, authenticate, fuzz, or exploit.

The checked-in scope list is a dated third-party mirror-derived candidate snapshot, not authoritative authorization. Confirm exact assets and asset types in HackerOne's current Scope tab before any active testing. The 0–100 priority is only an asset-review ordering hint, not CVSS, vulnerability risk, reachability, ownership, or bounty eligibility. See [the passive workflow](.github/workflows/snapchat-passive-intel.yml) and [SNAP v4 documentation](v4/README.md).

**Host-scope filter:** the current public mirror labels `*.sc-corp.net` as asset type `Other`, not URL. SNAP stores that entry under `reference_only_assets` and does not issue a CT hostname query for it until its exact type/handling is confirmed in HackerOne. `*.sc-core.net` remains the only wildcard queried as a URL host.
