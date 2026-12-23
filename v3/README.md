# SNAP v3 — Intelligence-led security research

This is a separate v3 engine. It does not replace SNAP v2, its persistent `workbench/`, or the v2 synthetic workflow.

## Install on Kali Linux

From the repository root:

```bash
bash v3/install.sh
snap3 self-test
```

The installer verifies the archive SHA-256, checks archive paths before extraction, installs into a versioned directory without overwriting an existing install, and preserves an existing `~/.local/bin/snap3` command.

If the command is not on PATH:

```bash
PYTHONPATH="$HOME/.local/share/snap3-v3/3.0.1" python3 -m snap3 self-test
```

Python standard library only; no third-party runtime dependencies.

## Start an assessment workspace

```bash
snap3 init engagements/my-assessment --name "Authorized assessment"
```

Edit `engagement.json` with the exact authorized program scope. Add sanitized evidence you are authorized to possess under `engagements/my-assessment/evidence/`:

- OpenAPI / Swagger JSON
- Postman collection JSON (filename includes `collection`)
- sanitized HAR captures
- source files (`.py`, `.js`, `.ts`, `.tsx`, `.jsx`)

Run:

```bash
snap3 analyze engagements/my-assessment
```

Outputs: `reports/latest.md`, `reports/latest.json`, and `.snap3/research.sqlite3` in the engagement workspace.

Record manual reviewer decisions:

```bash
snap3 triage engagements/my-assessment <fingerprint> --status needs-review --note "Reason and next check"
```

Statuses: `needs-review`, `validated`, `rejected`, `duplicate`. Decisions and first/last sightings persist in SQLite.

## Hunting intelligence

- Resolves effective OpenAPI security inheritance and explicit per-operation public declarations.
- Inventories routes from OpenAPI, Postman, HAR metadata and supplied source files.
- Python AST analysis (without executing target code) extracts route decorators, authentication markers, ID-based object lookups, owner/tenant comparisons, and simple request-body aliases flowing into generic update sinks.
- Raises evidence-backed leads for object-level authorization, writable privilege fields, sensitive response schemas, API-version auth drift, request-to-update flows, unscoped ID lookups, file/export routes, GraphQL, webhooks and identity lifecycle flows.
- Builds cross-route review paths such as create-object → object-reference operations and cross-version parity.
- Provides a validation plan, source locator, rationale, possible impact if confirmed, stable fingerprint and reviewer status for each hypothesis.

Scores rank investigation priority. They are not CVSS scores, proof of exploitability, or confirmed vulnerabilities.

## Safety and evidence quality

This release is file-only and makes **zero network requests**. It has no production crawler, HTTP client, exploit executor, brute-force routine or account automation. The self-test uses temporary fake evidence. Real validation must follow current program rules and be manually controlled within explicit authorization; automated runtime checks remain synthetic/local.

Before importing, remove cookies, bearer tokens, API keys, passwords, session IDs, personal data and secrets. Keep engagement evidence, reports and SQLite databases private—never commit them to this public repository.

## Known limits

This is an intelligence-led baseline, not a claim of a perfect autonomous hacker. OpenAPI may omit gateway/middleware policy; HAR path normalization is heuristic; JavaScript/TypeScript route extraction is regex-based; Python taint tracking is intra-function and conservative; middleware, service-layer and database policy checks may not be visible in a handler. Findings require human source review and reproducible local or explicitly authorized validation.

Next engineering priorities: framework-aware JS/TS ASTs, cross-function interprocedural data flow, framework-specific auth middleware resolution, schema-to-sink field tracing, and richer synthetic role/tenant test generation.
