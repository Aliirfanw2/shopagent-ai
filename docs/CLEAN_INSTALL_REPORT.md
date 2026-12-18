# ShopAgent AI release verification

**2026-12-18 · READY WITH LIMITATIONS for Agensi submission review.** Production acceptance still requires the deployment's real identity provider, Groq account and order ownership mapping. Marketplace delivery and native invocation are open.

## Release artifact

`dist/shopagent-ai-skill.zip` contains 45 UTF-8 runtime files, totaling 54,014 compressed bytes. SHA-256 is `b21721762dd0da5fe4dbc549a3a946f58e0f8d0510d0cf2035021a1865c9b3cb`. Two builds produced identical bytes. All entries matched the source allowlist and the extracted files. Archive integrity, root SKILL.md metadata, internal links, prohibited directories and common secret signatures passed validation. The package includes a placeholder .env.example, backend and frontend sources, policy text and installation instructions. It excludes actual environment files, tokens, customer databases, test fixtures, caches, model weights and installed dependencies.

## Findings and fixes

- PostgreSQL inserts could succeed while the application reported a conflict. Workflow reservations and rate-limit increments now use explicit SQL RETURNING. The PostgreSQL integration test exercises the permitted request, throttled request, checkpoint persistence, wrong subject and concurrent decision paths.
- Post-planning failures could strand a running reservation. Errors release only the matching uncommitted reservation so the same request can retry. A missing order consistently returns 404 on retry.
- A process crash could prevent retry indefinitely. After its 15-minute lease, an identical request can replace the abandoned reservation. The new checkpoint ID prevents the old worker from completing it. Active, pending and terminal requests retain their existing replay rules.
- Model-selected order IDs could differ from the customer's message. Model-routed order operations now require an exact ID token in the original text. Policy retrieval uses the customer's full question.
- Whitespace-only messages reached the planner. Pending lookups accepted thread names that chat could never create. Both inputs now receive validation errors. Origin settings accept spaces between comma-separated origins.
- Installed modules could search for .env relative to site-packages. Configuration now loads from the documented runtime directory while respecting existing environment variables.
- Updated deployment retry instructions and replaced obsolete archive evidence in the release checklist and this report.

## Executed checks

- Full repository pytest suite on Windows x64 and Python 3.13.5 with a temporary PostgreSQL 17 cluster and cached real MiniLM embeddings enabled: **76 passed, 0 failed, 0 skipped**. Tests include signed JWT validation, key selection, scopes, ownership, approval, denial, expiry, concurrent consumption, transaction rollback and recovery after reopening the database.
- Node API contract tests: **2 passed, 0 failed, 0 skipped**. A separate Chrome scenario passed connect, a real policy search with a source citation, status, cancellation request, reload/reconnect, rejection, approval and final status against Uvicorn and SQLite. The browser used synthetic orders, a test signing key and deterministic planner in the harness.
- Real local policy evaluation: 13 cases, recall@3 1.0, mean reciprocal rank 0.9375, abstention improved from 3/5 to 5/5. The Spanish telephone-support and holiday-refund questions scored 0.378 and 0.416. The lowest top score on the eight answerable questions was 0.455. Raising the threshold to 0.44 preserved recall and ranking on this set. The same data informed calibration, so these scores do not estimate merchant-wide accuracy. Four additional paraphrases covering refunds, used products, delayed deliveries and shipped cancellations each retrieved their expected source. No live Groq call contributed to these scores.
- Ruff, mypy, compileall, pip check, Python wheel and source distribution builds passed. A new frontend installation used npm ci and the release lockfile. Added the frontend compiler check to package.json and CI. TypeScript checking the frontend JavaScript and JSX, Oxlint, and the Vite production build passed. npm audit reported zero known vulnerabilities. The development-environment pip-audit found no known vulnerabilities among auditable packages and skipped the unpublished local project.

## Clean installation

A separate extraction and new Python 3.13.5 virtual environment resolved and installed the release dependencies. The installed wheel passed pip check. All 75 runtime tests passed with zero failures or skips against the installed package outside the source tree, including PostgreSQL and real embeddings. The remaining repository test checks the ZIP and passed separately. The final clean-environment pip-audit found no known vulnerabilities in auditable dependencies. From a separate working directory with isolated Python imports, it read the runtime .env, initialized an empty SQLite database and loaded all four bundled policies. Uvicorn returned 200 for health, 503 for readiness with missing provider settings and 401 for an unauthenticated chat request. The extracted frontend was built and served over loopback. The synthetic SQLite load check completed 120 of 120 requests successfully at concurrency eight.

This workspace had no Git metadata. The review used the working files, earlier local package copies and byte comparisons with the release archive. A commit-relative diff was unavailable.

## Installation and external acceptance

Use the commands in [INSTALL.md](INSTALL.md) from the extracted folder. Set AUTH_ISSUER, AUTH_AUDIENCE and AUTH_JWKS_URL for a trusted RS256 issuer, grant customer for customer access and orders:approve only after trusted human authorization for the same subject. Configure GROQ_API_KEY and an available tool-capable GROQ_MODEL, plus the merchant's independently verified order-to-subject mapping. Preload sentence-transformers/all-MiniLM-L6-v2 or permit its download. Supply DATABASE_URL for a production PostgreSQL deployment. The local integration used a freshly initialized cluster with a temporary password.

Agensi creator review, buyer-equivalent installation, live IdP and Groq calls, production TLS, real customer-data migration and native client invocation remain unverified. Agensi's individual temporary-script execution requires a separate authorized full-source installation for this multi-module runtime. See [the marketplace checklist](MARKETPLACE_CHECKLIST.md).
