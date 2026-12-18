# Agensi tool and delivery compatibility

Reviewed against Agensi's public documentation on 2026-12-18. Submit as one Agent Skill. Select zero hosted tools and remove any auto-detected suggestions that the skill does not call. A connected Agensi account can deliver listing instructions, while the runtime runs from a complete source tree in the buyer's environment.

## Packaging and installation

The ZIP contains one root `SKILL.md`, standard YAML `name` and `description`, local scripts, policy references, required configs, and runtime source. It uses only text files and excludes credentials, installed dependencies and build outputs. Agensi's web form accepts a ZIP up to 50 MB and can discover a single skill at its root. Its docs also state that attached scripts run individually from temporary files. ShopAgent modules and the database installer need a complete source tree and an installed Python environment, so run the install guide in a normal shell. Do not attempt module execution as an isolated Agensi script. Confirm the live buyer delivery and authorized source access before publication. [Packaging](https://www.agensi.io/docs/packaging) · [Agent loading](https://www.agensi.io/docs/how-agents-load-skills)

Agensi documents OAuth connection for Claude Code, Codex CLI and Cursor. Those agent connections load marketplace instructions. They do not install ShopAgent or provide its database, identity service or model credentials. Use the official client instructions for your version. [Agensi setup examples](https://www.agensi.io/tools) · [Runtime installation](INSTALL.md)

## Hosted tools and schema verification

Agensi's hosted tools run under the buyer's connected agent and are billed through Agensi when used. An instruction can specify a listed tool and its input requirements. Agensi documents `find_tools` for discovery and options, upload-time tool selection, and agent-side pricing and execution. A bundled script cannot invoke these tools through this route. This is incompatible with using an Agensi tool as a drop-in credential replacement inside the existing FastAPI planner. [Upload tool selection](https://www.agensi.io/docs/tools-in-skills) · [Hosted invocation](https://www.agensi.io/docs/skills-that-use-tools) · [Tool discovery](https://www.agensi.io/docs/submit-from-your-agent)

- **Order lookup and cancellation.** The public catalog includes storefront and web data capabilities. None reviewed provides ShopAgent's private SQL order access, canonical JWT subject binding, and transactional same-subject approval. Public commerce data is unsuitable for these flows. [Public tools catalog](https://www.agensi.io/tools)
- **Policy search.** The catalog's web-search capabilities query external sources. ShopAgent requires the merchant's reviewed local corpus and revision citations. Public search would change the source of truth and could transmit a private query. [Search tools](https://www.agensi.io/tools/search)
- **Model routing.** No suitable publicly documented Groq-compatible structured tool planner callable from the bundled Python runtime was verified. General AI media tools serve different workflows. Keep the existing server-side Groq configuration. [AI tools catalog](https://www.agensi.io/tools)

No live Agensi account or connected MCP schema discovery was available for this review. Consequently no hosted tool ID, argument contract, call, cost or availability was verified for ShopAgent. The existing local tool contracts are `get_order_status(order_id: str)`, `cancel_order(order_id: str)` for proposing an approval checkpoint, and `search_policy(question: str)`. Approval is a separate authenticated API call. Those Python/LangChain signatures are not Agensi tool schemas.

## Review and permissions

Declare local file access for policies, configuration, database initialization and Python/Node installation. Network access is needed for packages, preloading the embedding model, the configured IdP JWKS, and Groq for natural-language routing. Runtime order and approval data belong in the buyer's database. The agent should never upload credentials, raw order data or private transcripts into hosted tools. The buyer supplies an IdP and verified order mappings. See [security boundaries](SECURITY.md). Marketplace security scanning, permissions detection, human review and published client invocation are separate checks. [Agensi security review](https://www.agensi.io/docs/review-and-approval)
