---
name: shopagent-ai
description: Operate ShopAgent AI for authenticated order lookup, source-backed support policy questions, and cancellation requests that require a human decision. Use with a configured ShopAgent backend.
---

# ShopAgent AI

Use this skill when a customer needs their own order status, excerpts from the shop's policies, or a cancellation request. It runs against the buyer's ShopAgent FastAPI application. The optional web interface uses the same API.

## Install and configure

Follow [Install ShopAgent AI](docs/INSTALL.md) from an authorized full source tree. The guide covers Claude Code, Codex and Cursor discovery, Python installation, optional Node frontend, and explicit database setup. Configure an RS256 identity provider and owned order records. Set a server-side Groq key for natural-language routing. Policy search uses local embeddings and reviewed text from `app/rag/documents/`. SQLite works for local evaluation and PostgreSQL is available for configured deployments.

Use the host agent's normal shell and approved HTTP access to the configured ShopAgent instance. The local backend exposes order status, cancellation intent and policy search to its model as bounded functions. These are internal functions and require no Agensi-hosted tool selection. Never give the agent an unrestricted database session to serve customer requests.

## Run a workflow

- **Order status.** Send authenticated `POST /api/chat` with `thread_id`, a UUID `request_id`, and `message: "/status ORDER_ID"`. The direct command works during a Groq outage. Use the authenticated customer's subject and retry an identical message with the original request ID. A 404 means the order could not be found for that customer.
- **Policy search.** Use the same chat endpoint and ask a natural-language policy question. Return the relevant source excerpts and identify their cited policy file or revision. If evidence is missing, too broad, or unavailable, disclose that limitation and offer `/support` for contact guidance.
- **Cancellation.** Ask to cancel the exact order ID through chat. A processing order can return `approval_required` and the pending `approval_id`. Treat that result as a request awaiting review. Only after the human explicitly approves or rejects may the client send `POST /api/chat/approve` with the original `thread_id`, captured `approval_id` and a Boolean `approved`. Use a valid token with `orders:approve` for the same customer subject. Report only the outcome confirmed by the API.
- **Recovery.** Use `GET /api/chat/{thread_id}/pending` to recover the caller's unexpired approvals. A 409 requires checking current state rather than guessing an outcome or replaying the decision. On 401 reconnect through the configured IdP. On 403 request access through the normal authorization process. On 429 wait for `Retry-After`. On 503 or 504, report the temporary failure and check pending or order state before any new mutation request.

Send access tokens through the `Authorization: Bearer` header to the configured service only. Chat and pending state require `customer`. Identity comes from the validated token, and thread IDs never grant access. Keep tokens, keys, private order data and customer messages out of skill files, prompts to third-party tools, and logs. See [API details](README.md) and [security requirements](docs/SECURITY.md).

Responses reflect the configured SQL store and reviewed policy files. This skill provides no hosted runtime, commerce account synchronization, payment or refund execution, or ticket creation. Agensi tool compatibility and delivery limits are covered in [the tool report](docs/AGENSI.md).
