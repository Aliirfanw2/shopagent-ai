# ShopAgent AI

FastAPI customer support API, React chat UI, local policy retrieval, SQLAlchemy orders and durable human cancellation approvals. Release 0.2 replaces the unsafe in-memory graph interrupt with a transactional SQL workflow. The model only selects one validated tool; it cannot approve, supply identity, mutate orders directly, or generate authoritative business facts.

Install from the standalone repository or an authorized copy of the Agensi submission ZIP. Both use the same backend and frontend. The ZIP is the lean runtime distribution. The repository also carries tests, CI, packaging tools and engineering reports.

Start with [installation and configuration](docs/INSTALL.md) or read [SKILL.md](SKILL.md) for order, policy and cancellation workflows. A real RS256 identity provider and correctly mapped orders are needed for customer use. Groq is needed for natural-language routing. No Agensi hosted tools, subscriptions, or accounts are required to run the standalone runtime.

## Authentication and permissions

Configure `AUTH_ISSUER`, `AUTH_AUDIENCE`, and HTTPS `AUTH_JWKS_URL` for your external identity provider. Only RS256 JWT access tokens with valid signatures, issuer, audience, issued-at, expiry and subject are accepted. Keys are selected from the configured JWKS, cached for five minutes and refreshed for unknown key IDs. Tokens supplied by the browser are validated on every request. No local token minting, fallback user or shared API key exists.

Use one canonical, immutable IdP `sub` as `orders.customer_id`. Multiple issuers or tenants require separate deployments/audiences and databases. Do not assign ownership based on chat text or email. Access tokens require `scope: customer` for chat and pending state. Approval requires separately granted `scope: orders:approve` and the **same customer subject** as the checkpoint. A normal customer token cannot approve. The IdP must grant this scope only through a trusted human review/step-up flow. General staff cannot impersonate a customer by submitting a body field. A future cross-customer staff console needs explicit delegated authorization; it is intentionally not exposed here.

The frontend accepts an access token from your configured IdP and keeps it in memory. It supports authenticated requests, errors, timeouts, pending recovery and approval IDs. It is an integration interface, not a built-in identity service or a complete hosted login experience. Wire your IdP's authorization-code + PKCE login/step-up UI before customer-facing deployment. Reloading requires signing in again. Do not put tokens in local storage, URLs, source code or frontend environment variables.

## API contract

All protected endpoints take `Authorization: Bearer <access-token>`.

- `POST /api/chat`: `{"thread_id":"opaque-thread","request_id":"UUID","message":"Status of ORD1?"}`. Subject is taken exclusively from the token. Each new message needs a request UUID; retrying identical content with the same customer/thread/request returns its saved result. Different content for a used UUID returns 409.
- `POST /api/chat/approve`: `{"thread_id":"opaque-thread","approval_id":"UUID returned by chat","approved":true}`. Requires approval scope. Strict Boolean only. Expired, missing, wrong-customer, wrong-thread and consumed approvals return 409. A rejection consumes the approval without changing the order.
- `GET /api/chat/{thread_id}/pending`: only the caller's unexpired checkpoints; useful after a UI or server restart.
- `GET /health`: process liveness only.
- `GET /ready`: checks required configuration, schema access and policy files. It does **not** claim provider/JWKS network availability or embedding-model readiness; run those deployment smoke checks separately.

Chat responses contain `thread_id`, `message`, `approval_required`, and optional `approval` with `approval_id`, `action`, `order_id`, `expires_at`, `message`. Order IDs accept 1–50 ASCII letters/digits/underscores/hyphens, starting with a letter/digit. Missing and other customers' orders both return 404.

Each request is limited to 16 KiB streamed body bytes and 4,000 message characters. A shared database counter enforces `RATE_LIMIT_PER_MINUTE` per validated subject across workers. Deploy an edge IP limit, connection limit, body-read timeout and anonymous-request limit in front of the API. Application response deadline is 30 seconds; provider timeout is 20 seconds with no automatic retries; JWKS timeout is five seconds. A timed-out worker may still finish a checkpoint/transaction: recover pending state and reuse the original request UUID rather than blindly resubmitting mutations. Cancellation compare-and-set remains exactly once in the local database.

## Policies and model behavior

Reviewed UTF-8 policy sources live in `app/rag/documents/`. Sentence Transformers (`all-MiniLM-L6-v2`) embeds chunks locally. Search uses similarity-score threshold 0.44 and at most three chunks. Calibrate that threshold against real support questions before rollout. Policy replies show bounded source excerpts verbatim, never generated policy claims. Missing or unavailable evidence produces uncertainty. Model free text, multiple tool calls, unknown tools, injected identity fields and malformed arguments cannot execute order operations. SQL checkpoints keep a bounded summary of verified status reads by customer and thread. Raw conversation history is not stored.

## Repository-only checks and packaging

Run these from the full repository after installing `.[dev]`. These developer files are omitted from the marketplace ZIP.

```powershell
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m compileall -q app src scripts tests
.venv/Scripts/python -m ruff check app src scripts tests
.venv/Scripts/python -m mypy app --namespace-packages --explicit-package-bases
.venv/Scripts/python -m pip check
.venv/Scripts/python -m pip_audit
.venv/Scripts/python -m build
.venv/Scripts/python scripts/package_skill.py
# In frontend/: npm run lint; npm run build; npm audit
```

See [deployment and migration](docs/DEPLOYMENT.md), [security boundaries](docs/SECURITY.md) and the [Agensi tool and delivery report](docs/AGENSI.md). The packaging command produces `dist/shopagent-ai-skill.zip` and a SHA-256 sidecar. It includes runtime source, the optional frontend, policy files, configuration examples and essential documentation.

The full repository retains the Windows Python 3.13 dependency snapshot, benchmark scripts, Phase 2 and Phase 3 reports, integration design and release evidence. Production rollout still requires configuration and acceptance tests with your IdP, real order ownership mappings, Groq and PostgreSQL.

Use `/status ORDER_ID` for an owned lookup during a model outage and `/support` for human contact guidance. A short follow-up can reuse a recent order reference within the same customer session.
