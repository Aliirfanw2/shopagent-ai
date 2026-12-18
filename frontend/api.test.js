import assert from "node:assert/strict";
import test from "node:test";
import { apiOrigin, request } from "./src/api.js";

test("accepts TLS, same origin and loopback, rejects insecure and malformed URLs", () => {
  assert.equal(apiOrigin("https://support.example/api"), "https://support.example");
  assert.equal(apiOrigin("/", "https://support.example"), "https://support.example");
  assert.equal(apiOrigin("http://127.0.0.1:8000"), "http://127.0.0.1:8000");
  assert.throws(() => apiOrigin("http://support.example"), /HTTPS/);
  assert.throws(() => apiOrigin("https://name:secret@support.example"), /HTTPS/);
  assert.throws(() => apiOrigin("https://["), /valid/);
});

test("sends exact approval and surfaces a conflict without a success response", async (t) => {
  const body = { thread_id: "session", approval_id: "checkpoint", approved: false };
  t.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(url.pathname, "/api/chat/approve");
    assert.deepEqual(JSON.parse(options.body), body);
    assert.equal(options.headers.Authorization, "Bearer test-only");
    assert.equal(options.redirect, "error");
    return Response.json({ detail: "Approval expired" }, { status: 409 });
  });
  await assert.rejects(request("/api/chat/approve", "test-only", body), { status: 409, message: "Approval expired" });
});
