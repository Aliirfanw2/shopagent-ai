# Install ShopAgent AI

Use a shell with access to the full source tree, either an authorized copy of the release ZIP or the standalone repository. Put the extracted files under a folder named `shopagent-ai`. Keep the tree intact, since the backend imports its own modules and reads bundled policies. An Agensi MCP session alone does not install Python, Node, a database or an application server.

## 1. Install Python dependencies

Use Python 3.11 through 3.14. The clean release check uses Python 3.13 on Windows. Choose the virtual environment's Python interpreter explicitly.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install .
.venv/Scripts/python -m pip check
```

On macOS/Linux, use `.venv/bin/python` in place of `.venv/Scripts/python`. Dependency installation requires access to the configured package index. The first semantic policy search also needs the local embedding model in cache or access to its download source.

## 2. Configure and initialize

Copy `.env.example` to `.env` in the runtime directory. On PowerShell use `Copy-Item .env.example .env`; on macOS/Linux use `cp .env.example .env`.

- Point `AUTH_ISSUER`, `AUTH_AUDIENCE` and `AUTH_JWKS_URL` at your real identity provider. Use RS256 JWT access tokens with `sub`, `iss`, `aud`, `iat` and `exp`. Local status needs an access token but can run independently of Groq.
- Set `GROQ_API_KEY` to enable natural-language intent routing, including requests to search policies and start cancellation. Store it on the server. The app uses a buyer-configured Groq account.
- Keep the default SQLite database for single-machine evaluation. Use your own verified data and map each order to its immutable IdP subject. New installs start with no orders. See [database setup and migration](DEPLOYMENT.md) for PostgreSQL and trusted order import.
- Grant `customer` for lookup and chat. Grant `orders:approve` separately through a trusted approval flow. Its token must retain the subject that owns the checkpoint. For the provided browser UI, the token also needs `customer` to connect and read pending approvals.

```powershell
.venv/Scripts/python -m scripts.init_db
.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/health` for liveness and `/ready` for local database, configuration and policy availability. Readiness does not test Groq, JWKS connectivity or the embedding cache. The skill does not configure a live IdP or preload production orders.

## 3. Optional browser UI

Use a compatible Node.js version (20.19+ on 20.x, or 22.12+). In `frontend/` run `npm ci`, then `npm run dev`. Open the localhost URL shown. Connect with an access token issued for the configured ShopAgent API. Set `CORS_ORIGINS` on the backend to match the frontend and set `VITE_API_URL` in `frontend/.env.local` when overriding the default API URL. Browser variables are public. Keep keys and credentials out of them.

## 4. Verify a workflow

Use an existing test order owned by the bearer subject. Submit `/status ORDER_ID` to see the stored status. Ask a policy question such as “What does our return policy require before sending a product back?” and verify the answer against its quoted source. For cancellation, submit a natural-language request with the exact order ID. A processing order produces a pending approval. Confirm only after a human has expressly decided and the client has the correctly scoped token. Review [SKILL.md](../SKILL.md) for exact API fields and [security boundaries](SECURITY.md) before connecting real customers.

## 5. Make the instructions discoverable

In a trusted workspace, use the platform's normal skill registration or install the complete skill folder under the documented project path. Claude Code uses `.claude/skills/shopagent-ai/`. Codex uses `.agents/skills/shopagent-ai/`. For Cursor, use `.cursor/skills/shopagent-ai/` if supported by your installed client. With Agensi, use its documented agent connection to load the listing instructions. The runtime is still installed and operated in the buyer's shell from an authorized full source tree. Do not attempt to export protected marketplace content through an agent.

See [Claude Code skills](https://code.claude.com/docs/en/skills), [Codex skills](https://developers.openai.com/codex/skills), and [Agensi agent connections](https://www.agensi.io/tools). This release verifies local runtime installation and standard skill metadata. Native invocation and marketplace delivery in each client require separate acceptance testing.
