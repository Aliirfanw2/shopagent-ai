# Marketplace submission checklist

## Prepared locally

- [x] Frozen functionality and unchanged standalone runtime.
- [x] Root skill metadata, buyer install guide and tool compatibility report.
- [x] Runtime-only ZIP and matching SHA-256 sidecar.
- [x] Draft listing copy and seller pricing recommendation.
- [x] Scan the complete archive for missing references, bundled dependencies, secrets and private data.

## Submit and verify in Agensi

- [ ] Confirm you have distribution rights for the source, sample policies and frontend assets. Confirm the proposed name is available.
- [ ] Upload only the ZIP to [Creator Studio](https://www.agensi.io/dashboard/submit). Paste the prepared listing fields and choose pricing in the form.
- [ ] Verify detected permissions and remove any auto-suggested hosted tools. The intended hosted tool list is empty.
- [ ] Explain that the ZIP is a Python and optional Node project, and isolated script execution cannot install or run the multi-file runtime. Confirm the authorized full-source delivery route works for the buyer. If the marketplace host only delivers text instructions, provide an authorized source location in the listing before release.
- [ ] Review the scan and resolve actual findings. Intentional network access includes the IdP JWKS, Groq and the model download. The frontend makes authenticated HTTP requests to the configured API.
- [ ] Obtain Agensi approval. After publication, use a buyer-equivalent session to load the listing, follow the setup instructions and test one synthetic order, one policy query and one approval flow. Claude Code, Codex and Cursor each need a native test before claiming client-specific verification.
- [ ] Keep the application-facing production gates separate from marketplace approval. Verify the deployed IdP, order ownership mappings, provider credentials and database configuration before taking real customer traffic.

No submission, purchase, or marketplace acceptance has been performed.

Clean installation passed. See [the installation test report](CLEAN_INSTALL_REPORT.md). The report records the verified ZIP size, file count and checksum.
