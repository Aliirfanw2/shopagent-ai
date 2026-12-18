# Commerce integration design

The SQL order service remains the customer-facing authority. Start with provider-specific, read-only import into SQL. Introduce a normalized internal order observation with provider/store identity, immutable external order ID, verified local subject mapping, fulfillment status, and observation timestamp. Separate fulfillment and financial statuses when adding them. Never infer a delivery or refund result from a generic provider completion flag. Keep provider errors and stale observations explicit. A merchant administrator configures the store and secret reference outside chat. A support request can select only an already-authorized local order ID.

## Shopify first

Use the Admin GraphQL order query with a server-side app token, pinned API version and explicit least-privilege scopes. The order query accepts the Shopify order ID and can return fulfillment metadata. The default access window is 60 days. Additional order access and protected customer data permissions may require approval. Resolve internal order IDs to Shopify GIDs via a trusted import. Inspect GraphQL errors and throttling separately from HTTP status. Fetch only the fields required by the normalized contract. Verify ownership independently of Shopify display name or email. [Shopify Admin GraphQL order query](https://shopify.dev/docs/api/admin-graphql/latest/queries/order)

## WooCommerce next

Use the WooCommerce WC REST API v3 at the merchant's approved HTTPS origin with dedicated read-only credentials. Validate the installed version and merchant-specific order statuses with sandbox responses. Use store identity plus WooCommerce order ID as the provider key and an explicit local ownership mapping. A WooCommerce order state alone does not prove package delivery. [WooCommerce REST API](https://developer.woocommerce.com/docs/apis/rest-api/)

## Other providers

- Generic REST uses a merchant-specific adapter with an explicit versioned schema, configured allowed origin, server-side credentials and normalization fixtures. Provider URLs cannot come from model arguments or customer input.
- Shipping is a separate read-only tracking observation keyed by an already-authorized shipment. Preserve carrier event time, tracking state and freshness. Do not turn weather, estimates or stale scans into confirmed delivery.
- Email support receives a minimal ticket payload after user consent. Deduplicate sends with a durable dispatch record and provider confirmation. The current handoff displays contact guidance only.
- Payment adapters require separate permissions, approved amounts/currencies, immutable audit, a provider idempotency key and reconciliation. Retrying a payment or refund after an ambiguous outcome requires reconciliation first. Keep it out of model tools.

Before enabling checkout-side mutations, define operation-specific approval and durable dispatch/reconciliation across the local and provider systems. A local SQL commit alone cannot guarantee exactly-once effects at an external provider. Retry safe reads only with limited attempts and deadline-aware backoff. Add authenticated sandbox contract tests for real schema, timeouts, throttling, status mapping and ownership before rollout. Live adapters are not shipped because no store endpoints, credentials or verified ownership mapping are supplied.
