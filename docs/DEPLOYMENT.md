# Database and deployment

## Fresh installation

Use a separate migration role to create a PostgreSQL database/schema. Set `DATABASE_URL=postgresql+psycopg://...` using TLS per your infrastructure. Run `python -m scripts.init_db` from the repository root. This explicit installer creates version 2 tables (`orders`, `workflows`, `rate_windows`) and seeds no orders. It refuses to adopt legacy orders without customer ownership. Re-running on an existing version 2 schema preserves data. SQLAlchemy tables/columns are the schema source for this initial release; later schema changes must ship explicit versioned migrations.

For local tests SQLite is supported. Production multi-worker approval persistence should use PostgreSQL. Grant the runtime role SELECT/INSERT/UPDATE on the three tables and USAGE on the `orders` sequence. Grant DELETE on `workflows` for removal of a failed chat reservation. Without that grant the request fails safely, but a retry using the same request ID may remain blocked. Keep schema ownership, CREATE, DROP and DELETE on other tables out of the runtime role. Use a distinct restricted importer for trusted order ingestion. No administrative import/delete HTTP endpoint or model tool is exposed.

PostgreSQL connections set connect_timeout=5, statement_timeout=10s and lock_timeout=5s. Tune pool sizing and database connection limits together. Back up workflow and order tables consistently. Protect backups with access controls/encryption; do not roll back approvals independently of orders.

## Legacy ownership migration

Stop every old application worker first: the old version has unauthenticated access and in-memory approvals. Back up the database. All old pending approvals are deliberately invalidated; never import in-memory approval IDs. Build a mapping from **each order_id to verified canonical IdP subject** from your trusted commerce system. Never infer it from messages or assign a demo customer. With unverified rows, keep the old database offline and start a fresh empty version 2 database.

For PostgreSQL, under the migration role and a maintenance transaction:

```sql
BEGIN;
LOCK TABLE orders IN ACCESS EXCLUSIVE MODE;
ALTER TABLE orders ADD COLUMN customer_id VARCHAR(200);
-- Create a temporary verified_order_owners(order_id, customer_id) table and
-- load your reviewed mapping using parameterized import tooling.
UPDATE orders SET customer_id = v.customer_id
FROM verified_order_owners v WHERE orders.order_id = v.order_id;
-- The following fails and rolls back if ANY ownership remains unverified.
ALTER TABLE orders ALTER COLUMN customer_id SET NOT NULL;
CREATE INDEX ix_orders_customer_id ON orders(customer_id);
COMMIT;
```

Review duplicate mappings and foreign customer subjects before this step. Do not execute the template until the mapping table is populated and independently verified. Then run `python -m scripts.init_db` to create durable workflow/rate tables. For legacy SQLite demos, use a fresh database and re-import only verified rows; do not pretend that an unowned legacy database is secure. Validate row counts, ownership isolation, reject/approve/replay and rollback on your deployment database before switching traffic.

## Identity provider checklist

Register backend audience and a public browser client using authorization code + PKCE. Configure HTTPS issuer and JWKS URLs. Use immutable subjects and short-lived RS256 access tokens with exp/iat/sub/iss/aud. Grant customer scope to customers. Grant orders:approve only through a trusted human review or step-up flow for that same customer subject. Never let the browser choose arbitrary scopes or customer subjects. Token revocation follows expiry/JWKS rotation; instant per-user revocation requires your IdP introspection/gateway policy and is not implemented locally.

## Operations

TLS reverse proxy: bound request body-read time, connection counts, anonymous/IP request rates, upstream response time and allowed hosts. Do not trust inbound proxy identity headers. Disable sensitive access logs at the proxy. Application logs contain request IDs, status/duration and exception class only. No chat messages, bearer tokens, approval payloads or SQL values should enter logs. Set an appropriate log handler/level in your service runner.

Preload the embedding model into a controlled cache during deployment and restrict model outbound access as needed. Exercise a real retrieval and Groq call before rollout. Readiness does not perform paid/provider calls. Keep policy files under reviewed write access; retrieved text is evidence, never instructions to run tools.

Workflow checkpoints are retained for audit and deduplication. A failed chat releases its uncommitted reservation. After a worker crash, replay the same message with the original thread and request ID. An active reservation returns 409. After its 15-minute lease expires, the same request can reclaim it. Pending approvals expire after 15 minutes and are immutable in customer/order/action/thread association. Retention jobs should archive terminal/expired rows under a separate operations role; deleting idempotency rows permits the corresponding IDs to be reused, so retain them at least through your client retry horizon. Rate-window rows are bounded to authenticated subjects but also need lifecycle cleanup with account deletion.
