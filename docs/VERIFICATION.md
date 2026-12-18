# Phase 2 release verification

Date: 2026-12-18 (Asia/Karachi). **Not marked production-ready.** Local enforcement is implemented and tested. Real identity-provider configuration, order ownership migration, PostgreSQL and deployed browser acceptance remain external release gates.

## Engineering changes

RS256/JWKS authentication validates signature, required subject, issuer, audience, issued-at and expiration. Separate customer and approval scopes protect endpoints. Identity comes exclusively from the verified token. Every order read and cancellation write includes customer ownership; missing/not-owned orders both return 404. No model creation tool or administrative HTTP CRUD endpoint exists.

Transactional SQL checkpoints replace the unsafe in-memory graph interrupt, whose rejection edge could still reach cancellation. They bind customer/order/operation/thread/request/digest/expiry/state/actor and saved result. Conditional approval consumption and owned Processing-to-Cancelled update share one transaction. Rejection, expiry, replay and missing state cannot mutate orders. Idempotent chat requests and pending recovery survive reconnects/restarts.

The bounded model planner accepts exactly one allowlisted tool with exact argument keys/types. Generated business/policy claims are discarded. Policy responses return bounded source excerpts with uncertainty on missing/unavailable evidence. A vector-store relevance-function incompatibility found by tests was fixed using its actual cosine similarity score.

API controls include strict schemas, streamed body limits, database-backed per-subject rate limits, safe errors, content-free structured logs, CORS, provider/request/database deadlines, and distinct liveness/readiness checks. See README for timeout semantics and readiness limitations. Frontend now sends bearer/request/approval IDs, uses random session threads, recovers pending state, preserves failed approvals and avoids response logging. Its in-memory token interface needs the real IdP's PKCE login/step-up UI before public rollout.

## Python automated tests — passed

Final full run: **63 passed, 1 skipped in 30.75 seconds**. Evidence: [pytest-results.xml](pytest-results.xml). After making liveness asynchronous to avoid the model worker pool, all 45 API tests passed again; lint, type checking, compilation, wheel/sdist build and ZIP packaging checks also passed again.

```powershell
$env:HF_HOME = Join-Path (Get-Location) '.model-cache'
$env:HF_HUB_OFFLINE = '1'
$env:SHOPAGENT_REAL_RAG_TEST = '1'
.venv/Scripts/python -m pytest -q --junitxml=docs/pytest-results.xml
```

The single skip is real PostgreSQL integration: SHOPAGENT_TEST_POSTGRES_URL is not configured. Default isolated runs also skip the opt-in real embedding integration unless enabled.

Coverage: JWT claim/signature/expiry/scope validation; JWKS key selection/unknown keys/outage; ownership/status/ID validation; prompt identity injection; cancellation grant/rejection/expiry/missing/wrong-customer/wrong-thread/wrong-operation/replay; duplicates; concurrent decisions; restart recovery; status-change race; transaction rollback after order-write failure; provider errors/timeouts; database failure; rate/body limits; safe errors; CORS; health/readiness; malformed/multiple/unknown tool calls; direct-tool denial; missing policies; retrieval outage; source handling; irrelevant retrieval; actual embeddings; ZIP frontmatter/files/exclusions.

API integration uses real FastAPI middleware, signed test JWTs and file-backed SQL through TestClient, with the external planner mocked. It covers chat-to-approval-to-order-update. It is not a real Groq or live-browser end-to-end test.

## Compilation, lint and type checking — passed

Python 3.13.5 compileall covered app/src/scripts/tests. Ruff passed over the same directories. Mypy passed over 21 app source files, including check_untyped_defs, namespace packages and explicit package bases. This is not strict-mode typing of every external-library integration.

## Python installation and dependencies — passed

Created a clean .venv and installed the editable project plus development dependencies. Initial sandbox network denial was resolved with an approved network retry. Removed unnecessary community/classic loader packages and used core Document plus UTF-8 reads. Reinstalled editable metadata after declaration changes. pip check reports no broken requirements. A no-index dry-run against requirements.lock plus the declared project extras resolved entirely from the installed environment. requirements.lock records the verified Windows/Python 3.13 runtime/dev dependency closure. Other declared interpreter/platform combinations were not executed.

## Dependency security — passed after fixes

Initial npm audit found high/critical source-map-js/Vite advisories. Compatible patches updated the lockfile and Vite minimum. Final npm audit: **zero vulnerabilities**.

Initial pip-audit found advisories in the venv's bundled pip 25.1.1. Upgraded it to 26.3.1. Final pip-audit: **no known vulnerabilities**, see [python-audit.json](python-audit.json). These checks cover known advisories, not undisclosed flaws.

## Frontend installation, lint and build — passed

Node v22.22.2. Clean npm ci, npm run lint and npm run build passed with Vite 8.4.4 after the final UI/lockfile changes. frontend/dist contains the build and is excluded from the source ZIP. Live browser/IdP acceptance was not executed because provider configuration is absent.

## RAG/model verification

Actual all-MiniLM-L6-v2 download, CPU load, chunking, embeddings and source extraction succeeded. A shipping question retrieved shipping_policy evidence. An unrelated particle-accelerator question returned no documents at threshold 0.35. This also passed as an opt-in integration test. Threshold calibration across a full real support dataset remains required. Groq execution/model-specific tool quality was not exercised because no production credential was supplied. Isolated tests cover model outages, malformed calls and timeouts.

## Database and approval verification

File-backed SQLite proves ownership, persistence after engine disposal/recreation, concurrent duplicate decisions, rejection/expiry and rollback when order storage fails. The installer refuses unowned legacy schemas. PostgreSQL-compatible storage/timeouts and an opt-in isolated-schema integration test are included. No PostgreSQL server, psql or Docker executable is available here; PostgreSQL was **not executed**. GitHub CI is configured with a PostgreSQL service; CI itself has not run here.

## Python/skill packaging — passed

Python wheel/sdist builds succeeded. Inspected wheel contents include runtime, policy data and scripts/init_db.py. Installed the wheel into a separate target and confirmed that its own app imports, database setup module and all four bundled policy files load successfully. Root SKILL.md passed the supplied skill-creator validator. ZIP tests inspect frontmatter, required runtime/frontend/test files, integrity and cache/database/secret exclusions. Final archive: dist/shopagent-ai-skill.zip. Build output: [python-build.txt](python-build.txt).

Agensi public format/packaging/tool documentation was inspected; source URLs and scope are in [AGENSI.md](AGENSI.md). This is a repository/instruction skill with no hosted Agensi tool registrations. Marketplace upload, review and acceptance were **not executed**; local validation does not establish marketplace acceptance.

## External requirements and release gate

1. Configure real HTTPS issuer/JWKS/audience and verify real scopes, rotation/expiry and trusted human approval grant. Wire the frontend's IdP PKCE login/step-up flow.
2. Import independently verified order-to-subject mappings under a restricted migration role. Never adopt unowned/demo data as customer data.
3. Provision PostgreSQL; run the supplied test plus actual migration, backup/restore and multi-worker checks.
4. Supply Groq credentials and run provider/tool/outage/latency acceptance tests. Provision the embedding cache and evaluate real support retrieval quality.
5. Deploy TLS, edge IP/anonymous limits, connection/body-read deadlines, restricted DB roles, audit retention, backups and safe log handling.
6. Complete browser acceptance and Agensi marketplace acceptance if needed.

No unresolved failure remains in the executed local checks. Earlier test/audit failures were fixed and rechecked. External checks remain deliberately unclaimed, so the project must not yet be called production-ready.
