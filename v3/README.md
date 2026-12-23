# SNAP v3 — Intelligence-led security research

This is a new, isolated v3 engine. It does not replace the existing SNAP v2 lab, its persistent `workbench/`, or the existing long-running synthetic workflow.

## Install on Kali Linux

From the repository root:

```bash
bash v3/install.sh
snap3 self-test
```

If `snap3` is not on PATH, use:

```bash
PYTHONPATH="$HOME/.local/share/snap3-v3/3.0.0" python3 -m snap3 self-test
```

No extra Python runtime packages are needed; the engine uses Python standard library only.

## Start using it

```bash
snap3 init engagements/my-assessment --name "Authorized assessment"
```

Edit the generated `engagement.json` to record the program and precise authorized scope. Put sanitized evidence you are authorized to possess in `engagements/my-assessment/evidence/`:

- `openapi.json` / `swagger.json`
- Postman collection JSON (filename includes `collection`)
- HAR captures (`.har`)
- Source files (`.py`, `.js`, `.ts`, `.tsx`, `.jsx`)

Run analysis:

```bash
snap3 analyze engagements/my-assessment
```

Outputs: `reports/latest.md`, `reports/latest.json`, and `.snap3/research.sqlite3` in the engagement workspace.

Triage a hypothesis after manual review:

```bash
snap3 triage engagements/my-assessment <fingerprint> --status needs-review --note "Reason and next check"
```

Allowed statuses: `needs-review`, `validated`, `rejected`, `duplicate`. Triage decisions persist when the next analysis is run.

## What it does differently

- Ingests API contracts, sanitized traffic metadata and selected source files you provide.
- Tracks effective OpenAPI security inheritance and explicit per-operation public declarations.
- Identifies object-reference write routes, privilege/ownership fields, sensitive response fields, version-to-version auth drift, file routes, GraphQL, webhook and identity lifecycle review leads.
- Builds workflow review edges such as create-object → object-reference operations.
- Produces each hypothesis with source locator, rationale, potential impact if confirmed and a safe validation plan.
- Stores stable fingerprints, first/last sightings and reviewer dispositions in SQLite.

The priority score is a heuristic—not CVSS, not a finding severity, and not evidence of exploitability. Hypotheses require implementation-level confirmation, route reachability, authorization-boundary evidence and demonstrated impact.

## Strict safety behavior

This release is file-only and makes **zero network requests**. It has no production scanning mode, crawler, HTTP client, exploit executor, brute force, or account workflow. The self-test generates temporary fake OpenAPI evidence and tests detector logic only. Any real target validation must follow the current program rules and the authorization you actually have; use human-controlled testing and synthetic accounts/data as required.

Remove cookies, Authorization headers, API keys, passwords, session IDs, personal data and secrets before importing evidence. Keep engagement evidence, reports and SQLite databases private; do not commit them to the public source repository.

## Limits / next engineering phases

This is a usable intelligence-led baseline, not a claim of a perfect autonomous hacker. OpenAPI may omit gateway/middleware policy; HAR path normalization is heuristic; source route extraction is regex-based rather than AST/taint analysis; business logic and runtime state are not inferred automatically. The next high-value additions are framework-aware AST call graphs, data-flow/taint tracing, role/tenant matrices from source, and local model-assisted hypothesis drafting grounded strictly in retrieved evidence.
