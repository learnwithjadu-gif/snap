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

## Snapchat passive asset intelligence

The separate `SNAP v4 — Snapchat Passive Asset Intelligence` workflow is explicitly opt-in. It uses the reviewed candidate list in `engagements/snapchat/scope.json` and requests public certificate-transparency metadata from `crt.sh` only. It does not resolve DNS or contact the discovered hostnames. The workflow requires `confirm_scope_snapshot=true`, masks the GitHub-provided token without using it for research, and uploads a 14-day JSON/Markdown inventory artifact.

The scope list is a dated third-party mirror-derived snapshot. The official HackerOne Scope tab remains authoritative; confirm every asset and asset type there before any active testing. The deterministic 0–100 number is an asset-review priority only, not CVSS, a vulnerability score, a claim of reachability, or bounty eligibility. Core static analysis remains local-file-only; only this opt-in metadata workflow makes outbound requests to `crt.sh`.

**Host-scope filter:** the current public mirror labels `*.sc-corp.net` as asset type `Other`, not URL. SNAP stores that entry under `reference_only_assets` and does not issue a CT hostname query for it until its exact type/handling is confirmed in HackerOne. `*.sc-core.net` remains the only wildcard queried as a URL host.

### CT provider fallback

The Snapchat passive workflow queries crt.sh first. If a configured scope query fails, the workflow-side adapter at `.github/scripts/snapchat-certspotter-fallback.py` retries only that failed pattern through SSLMate Cert Spotter API v1. The adapter has a fixed HTTPS provider hostname (`api.certspotter.com`), same-host redirect enforcement, per-request timeout, bounded response size, exact scope-pattern matching, and out-of-scope filtering. It never resolves or connects to discovered Snapchat hosts. The mocked tests are in `.github/scripts/test_snapchat_certspotter_fallback.py`.

The fallback source is metadata-only. Its returned SAN names are candidate asset records, not proof of current reachability, ownership, vulnerability, or bounty eligibility. Source errors remain in the JSON/Markdown report, and the overall status stays `partial` when either provider returns errors.
