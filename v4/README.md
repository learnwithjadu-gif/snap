# SNAP v4 — Offline Research Runner

SNAP v4 is a standard-library-first, evidence-first static research engine. It reads only local, sanitized evidence under an engagement's `evidence/` directory. It never sends requests to a target, crawls production, attempts authentication, executes exploit payloads, or brute-forces inputs.

## Repository layout

- `v4/snap4/` — CLI, analyzers, graph scoring, SQLite memory, and reporters.
- `v4/fixtures/` — intentionally vulnerable and hardened synthetic Python examples.
- `v4/tests/` — offline tests and regression checks.
- `.github/workflows/snap-v4-runner.yml` — manually dispatched and PR-triggered CI runner.
- `engagements/synthetic-demo/` — safe, fake input demonstrating the runner end to end.

## Inputs

Put sanitized files under `engagements/<name>/evidence/`:

- OpenAPI / Swagger JSON. YAML is supported when PyYAML is already available; the base CI install does not download it.
- Postman collection JSON and sanitized HAR metadata (query values are discarded when route inventory is built).
- Python source (`.py`) and JavaScript / TypeScript source (`.js`, `.jsx`, `.ts`, `.tsx`).
- GraphQL SDL (`.graphql`, `.gql`) and Protobuf (`.proto`) schema snapshots.
- Synthetic local test fixtures.

Remove cookies, bearer tokens, API keys, passwords, session identifiers, personal data and secrets before committing evidence. This repository intentionally includes only fake data.

## Local CLI

From the repository root:

```bash
PYTHONPATH="$PWD/v4" python -m snap4 self-test
PYTHONPATH="$PWD/v4" python -m unittest discover -s v4/tests -v
PYTHONPATH="$PWD/v4" python -m snap4 init engagements/my-assessment --name "Authorized offline assessment"
# Add sanitized files to engagements/my-assessment/evidence/.
PYTHONPATH="$PWD/v4" python -m snap4 analyze engagements/my-assessment
PYTHONPATH="$PWD/v4" python -m snap4 triage engagements/my-assessment FINGERPRINT --status needs-review --note "Review rationale"
```

Outputs are written to `reports/latest.md`, `reports/latest.json`, `reports/results.sarif`, and `.snap4/research.sqlite3` within the engagement.

## One-click GitHub runner

Open **Actions → SNAP v4 Offline Research Runner → Run workflow**. Select the engagement folder and choose `self-test`, `analyze`, or `diff`. `diff` reads `baseline_ref` from the already-checked-out local Git object database using `git archive`; it does not fetch or contact a target. The default workspace is the synthetic demo.

The workflow is constrained to `contents: read`, uses commit-pinned official Actions, disables checkout credential persistence, masks the GitHub-provided read-only token without using it, sets a job timeout, installs no third-party package, and retains reports for 14 days.

## Analysis behavior

### Python

The AST pass builds a module-local function call graph and propagates request-derived variable taint through straightforward positional/keyword helper calls and aliases. It correlates object-ID lookups, update/save sinks, route decorators, and visible authentication/ownership checks. It does not execute source code. It is intentionally conservative and cannot resolve dynamic dispatch, arbitrary inter-module imports, decorators/middleware outside supplied code, database row policies, or complex aliases.

### JavaScript / TypeScript

A pluggable adapter attempts Tree-sitter when `tree-sitter-language-pack` or `tree-sitter-languages` is already installed. It gracefully falls back to deterministic route-local regex extractors. The fallback is not a complete JavaScript/TypeScript AST or interprocedural dataflow engine.

### Contracts

OpenAPI JSON is normalized into endpoints, inherited/explicit security state, request/response schema fields, and JSON pointers. GraphQL SDL and Protobuf message/service snapshots are inventoried and semantically diffed for field, type, visibility/access metadata, endpoint, authorization, and API-version drift where that metadata exists. YAML is parsed only when an optional PyYAML installation is already available; SNAP's base runtime remains dependency-free.

### Proof gate and evidence memory

A candidate is persisted only when it has at least one concrete source line or schema/JSON pointer. Fingerprints are deterministic; the snapshot manifest records SHA-256 hashes of every accepted evidence file. SQLite stores snapshot lineage, sightings, transition state (`new`, `regressed`, `resolved`), and manual triage (`needs-review`, `validated`, `rejected`, `duplicate`). Reviewer status survives later analyses.

Priority scores are deterministic research-priority hints (0–100), not CVSS and not exploitability claims. The actor → endpoint → object ID → state mutation → sink graph explains how the supplied evidence relates.

## Validation and limits

`self-test` expects a synthetic vulnerable fixture to be detected, a hardened fixture not to be flagged, schema-diff checks to pass, and zero outbound socket calls. Unit tests repeat the offline network guard.

Static evidence is not runtime proof. Findings must be reviewed against omitted framework middleware, API gateways, authorization services, database policies, and actual program scope. Do not commit real engagement evidence, reports, tokens, or personal data to this public repository.

## SNAP v5 — Passive archive-only research

The separate `SNAP v5 — 3-hour Snapchat Archive Research` workflow performs bounded public-archive discovery and local static analysis. It queries Common Crawl CDX and Internet Archive Wayback CDX for archived static JavaScript/modules, source maps (including embedded `sourcesContent`), GraphQL/Protobuf schemas, and named OpenAPI/Swagger/manifest JSON. Common Crawl matching distinguishes domain wildcards, URL prefixes and exact URL paths; Wayback queries are filtered for relevant static captures before the result limit.

The default branch-push run budgets 170 minutes for research under a 180-minute GitHub job cap. It checks the fixed archive-provider allowlist, limits response and record sizes, delays between provider requests, checkpoints reports and stops when the work queue or configured caps are exhausted. The engine analyses archived text locally; it does not connect to Snapchat production hosts, resolve target DNS, scan ports, crawl live pages, authenticate, change state, fuzz or exploit.

The seven Critical URL/source-code definitions are locked in code as well as in `engagements/snapchat/scope.json`. In particular, `*.sc-corp.net` is not treated as a URL wildcard, and Lens Studio is limited to `/api/up`. Scope is a dated third-party snapshot; the authenticated HackerOne Scope page is authoritative. Keep the 21 local regression tests green before changing the source bundle.

Outputs are `archive-audit.json` / `archive-audit.md`, plus partial checkpoint reports during the run. Findings are **archive-derived review leads**, not confirmed vulnerabilities, live reachability or CVSS. The engine does not store raw source files, personal data or secret values.
