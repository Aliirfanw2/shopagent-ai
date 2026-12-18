from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app import telemetry
from app.agent.graph import plan
from app.provider_guard import ProviderGuard
from app.rag import loader


def chat(env, msg, subject="alice", thread="phase3"):
    return env.client.post(
        "/api/chat",
        headers={"Authorization": "Bearer " + env.token(subject)},
        json={"thread_id": thread, "message": msg, "request_id": str(uuid4())},
    )


def test_order_memory_is_scoped_and_read_only(env):
    assert "Processing" in chat(env, "/status ORD1").json()["message"]
    assert "Processing" in chat(env, "Any update?").json()["message"]
    for response in (chat(env, "Any update?", "bob"), chat(env, "Any update?", thread="other")):
        assert "provide an order ID" in response.json()["message"]
        assert "ORD1" not in response.text
    assert chat(env, "/status ORD1", "bob").status_code == 404
    chat(env, "/status ORD3")
    assert "provide an order ID" in chat(env, "Any update?").json()["message"]


def test_handoff_does_not_claim_ticket(env):
    reply = chat(env, "/support")
    assert reply.status_code == 200
    assert "has not opened a support ticket" in reply.json()["message"]


def test_metrics_permission_and_privacy(env, monkeypatch):
    assert env.client.get("/metrics").status_code == 401
    assert env.client.get("/metrics", headers={"Authorization": "Bearer " + env.token()}).status_code == 403
    monkeypatch.setenv("MODEL_INPUT_USD_PER_MILLION", "2.5")
    monkeypatch.setenv("MODEL_OUTPUT_USD_PER_MILLION", "10")
    chat(env, "/status ORD1")
    response = env.client.get("/metrics", headers={"Authorization": "Bearer " + env.token(scope="ops:metrics")})
    assert response.status_code == 200
    assert response.json()["latency_ms"]["api_chat"]["count"] > 0
    assert "estimated_model_usd" in response.json()
    assert all(value not in response.text for value in ("ORD1", "alice", "phase3"))


def test_usage_metadata(monkeypatch):
    from app import llm

    before = telemetry.snapshot()["counters"].get("model_input_tokens", 0)
    response = SimpleNamespace(tool_calls=[], usage_metadata={"input_tokens": 17, "output_tokens": 3})
    provider = SimpleNamespace(bind_tools=lambda _: SimpleNamespace(invoke=lambda _: response))
    monkeypatch.setattr(llm, "get_llm", lambda: provider)
    assert plan("some question") is None
    assert telemetry.snapshot()["counters"]["model_input_tokens"] == before + 17


def test_breaker_open_and_recovery(monkeypatch):
    from app import provider_guard

    clock = [100.0]
    monkeypatch.setattr(provider_guard, "monotonic", lambda: clock[0])
    guard = ProviderGuard(threshold=1, cooldown=10)

    def outage():
        raise RuntimeError("unavailable")

    with pytest.raises(RuntimeError):
        guard.call(outage)
    with pytest.raises(HTTPException) as unavailable:
        guard.call(lambda: pytest.fail("open circuit invoked provider"))
    assert unavailable.value.status_code == 503
    clock[0] += 11
    assert guard.call(lambda: "healthy") == "healthy"


def test_provider_concurrency_is_bounded():
    guard = ProviderGuard(concurrency=1)
    entered, release = Event(), Event()

    def slow():
        entered.set()
        assert release.wait(5)

    with ThreadPoolExecutor(1) as pool:
        running = pool.submit(guard.call, slow)
        try:
            assert entered.wait(5)
            with pytest.raises(HTTPException):
                guard.call(lambda: pytest.fail("overloaded provider invoked"))
        finally:
            release.set()
        running.result()


def test_policy_revision_and_deduplication(tmp_path, monkeypatch):
    one, duplicate = tmp_path / "one.txt", tmp_path / "duplicate.txt"
    one.write_text("Some published policy.")
    duplicate.write_text("Some published policy.")
    monkeypatch.setattr(loader, "policy", {"one": one, "duplicate": duplicate})
    documents = loader.load_documents()
    assert len(documents) == 1
    revision = documents[0].metadata["revision"]
    one.write_text("Changed published policy.")
    assert loader.load_documents()[0].metadata["revision"] != revision


def test_provider_outage_releases_request_for_safe_retry(env, monkeypatch):
    from app.services import workflows

    def fail(_):
        raise TimeoutError("private provider details")

    body = {"thread_id": "retry", "message": "My order", "request_id": str(uuid4())}
    headers = {"Authorization": "Bearer " + env.token()}
    monkeypatch.setattr(workflows, "plan", fail)
    first = env.client.post("/api/chat", json=body, headers=headers)
    assert first.status_code == 504 and "private" not in first.text
    monkeypatch.setattr(workflows, "plan", lambda _: ("get_order_status", "ORD1"))
    retry = env.client.post("/api/chat", json=body, headers=headers)
    assert retry.status_code == 200 and "Processing" in retry.json()["message"]


def test_shared_rate_limit_under_concurrency(env, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "4")
    with ThreadPoolExecutor(8) as pool:
        statuses = list(pool.map(lambda _: chat(env, "/status ORD1").status_code, range(8)))
    assert statuses.count(200) == 4
    assert statuses.count(429) == 4
