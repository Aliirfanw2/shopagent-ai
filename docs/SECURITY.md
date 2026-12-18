# Threat-oriented engineering review

## Enforced boundaries

Broken object authorization: order SELECT and cancellation UPDATE always include the JWT subject. Not-found and not-owned are indistinguishable. Thread IDs are client-selected routing labels, never credentials. Workflow IDs alone do not authorize decisions or recovery.

Approval manipulation: the database records customer/order/thread/request/action (the only supported mutation is cancellation), expiry, decision state and actor subject. Conditional pending-to-terminal UPDATE and Processing-to-Cancelled UPDATE share one transaction. Concurrent decisions allow at most one state change; rollback prevents approval consumption if order storage fails. Rejection does not route through any mutation tool. Missing database/state returns a safe failure. Old in-memory graph execution was removed because its rejection edge could still execute the cancellation ToolNode.

Prompt injection: model planning has a closed tool allowlist, one-call bound, exact argument keys and type/size validation. No identity/approval/admin fields are model-controlled. Order tools cannot be invoked directly. Generated prose is discarded as authoritative evidence. Policy excerpts are not sent back to an action-capable model. RAG supports uncertainty and exposes document basenames rather than filesystem paths. Reviewed policy files remain a trusted administrative input.

Secret exposure: credentials remain server-side; browser tokens live in memory. Logs omit content, query strings, exception messages and SQL values. Validation errors omit reflected input. Exceptions return generic 503; provider/IdP network timeout and rate-limit failures cannot mutate orders. JWT algorithm is fixed to RS256, and required expiry/issued-at/issuer/audience/subject claims are checked against a configured HTTPS JWKS source.

Denial of service: streamed request byte limit, message/context limit, one model call, fixed provider timeout, bounded retrieved excerpts and persistent per-subject rate counters. Edge limits remain required for anonymous traffic and slow clients. A response timeout is not a guarantee that an already-running synchronous transaction was cancelled; clients must recover/query state before retrying.

## External release gates

Verify the real IdP's token/scopes/rotation and step-up flow, map all actual orders to canonical subjects, test on PostgreSQL, exercise actual embedding relevance and provider failures, deploy TLS/proxy limits and backup recovery, and conduct a deployment-specific security review. Unit tests with signed local test JWTs prove enforcement code paths; they do not validate your IdP configuration. No refund/payment operation exists and none is claimed.
