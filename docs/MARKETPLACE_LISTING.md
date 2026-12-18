# Marketplace listing draft

## Name

ShopAgent AI Customer Support

## Summary

Run a customer support agent that checks authenticated order status, quotes your store policies, and routes cancellations through explicit human approval.

## What it does

- Check the status of an order linked to the signed-in customer.
- Search reviewed store policy documents and return source excerpts.
- Create a pending cancellation request for a processing order.
- Enforce a separate human decision before changing the order.
- Recover pending approvals and provide a direct order-status command during model outages.

## Who it is for

- Store technical operators setting up authenticated support with their own identity provider and order records.
- Developers evaluating a locally run assistant with a documented API and optional chat interface.
- Support teams that need policy references and a deliberate cancellation approval step.

## About this skill

Support teams need access to order and policy details without guessing who owns an order or promising a change before it happens. ShopAgent AI packages an installable customer support application and instructions for operating it on your own machine or infrastructure.

### How it works

Start the backend and connect with a valid access token. The service matches the signed-in customer to stored orders. Policy questions return excerpts from the configured documents with source references. If an eligible order needs cancellation, ShopAgent records a pending request and waits for a separately authorized human decision.

### Requirements and installation

Install the Python runtime from the complete source tree, configure your identity provider and data store, initialize the database, and start the backend. Python 3.11 through 3.14 is supported by the package declaration. Node is optional for the React interface. Natural-language routing uses your own Groq credentials. Semantic policy search uses a downloaded local embedding model. The listing uses no Agensi hosted tools. See the included install guide for commands, supported clients and external requirements.

### Security

The API validates signed access tokens and scopes. Order access is restricted to the authenticated owner. Cancellation decisions are tied to the original customer, order and conversation and can be consumed once. Configure credentials on your server and use reviewed policy text and verified ownership records.

### Known limitations

Installation supplies source and setup instructions. Buyers configure their own runtime, identity provider and order data. The service operates on its own configured database and has no live Shopify or WooCommerce sync. Cancellation updates the stored order status. It does not send a message to a carrier or issue a refund. A policy search can return related excerpts that do not answer every question. The browser interface accepts an access token from your identity provider and does not offer built-in single sign-on.

## Example requests

- `/status ORD1` returns the status stored for the signed-in customer's order.
- “What should I do before sending back an item?” asks for evidence from the return policy.
- “Cancel order ORD1” starts review for an eligible order. The service changes its stored status only after an authorized affirmative decision.

## Compatibility note

Targeted at Agent Skills clients such as Claude Code, Codex and Cursor with access to a separately installed ShopAgent runtime. Standard metadata and a clean runtime installation are tested. Marketplace delivery and native invocation still require a live listing test.

## Seller fields

- Suggested categories: E-commerce, Support & Success, and APIs & Backend. Use only matching names available on the submission form.
- Tags: customer support, order status, cancellation approval, policy search, Python.
- Agensi tools: leave empty.
- Permissions to review: local Python execution, optional Node environment, policy/configuration files and the configured database. Network access covers package installation, the embedding model download, the configured identity provider, and Groq.
- Proposed pricing, entered only in the pricing field: **Free for launch** while confirming delivery and onboarding. **US$9 one-time** is a subsequent option if a polished install and support experience justify charging for the packaged release. Do not paste these amounts into the public description. [Agensi pricing options](https://www.agensi.io/docs/pricing-your-skill)

## See it in action

Example from the local verification setup with a synthetic order. The customer signs in with an access token scoped to customer support and enters `/status ORD1`. ShopAgent replies `Order ORD1: Processing`. A second customer looking up that same identifier receives `Order not found`. The same response is used when the order does not exist. That behavior keeps the service from confirming another customer's order. If the first customer asks to cancel a processing order, ShopAgent shows an approval request. A separately authorized decision must be recorded before the app can confirm that the stored status changed.
