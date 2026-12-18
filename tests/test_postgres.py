"""Opt-in real PostgreSQL transaction/restart integration. Uses an isolated schema."""

import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app import main
from app.auth import Principal
from app.database.connection import Base
from app.models.order import Order
from app.schemas import ApprovalRequest, ChatRequest
from app.services import workflows


@pytest.mark.skipif(not os.getenv("SHOPAGENT_TEST_POSTGRES_URL"), reason="Dedicated PostgreSQL test URL not configured")
def test_postgres_durable_atomic_approval(monkeypatch):
    schema = "test_shopagent_" + uuid4().hex
    root = create_engine(os.environ["SHOPAGENT_TEST_POSTGRES_URL"])
    with root.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = root.execution_options(schema_translate_map={None: schema})
    factory = sessionmaker(engine, expire_on_commit=False)
    try:
        Base.metadata.create_all(engine)
        with factory.begin() as db:
            db.add(Order(order_id="PG1", customer_id="alice", status="Processing"))
        monkeypatch.setattr(workflows, "SessionLocal", factory)
        monkeypatch.setattr(workflows, "plan", lambda message: ("cancel_order", "PG1"))
        principal = Principal("alice", frozenset({"customer", "orders:approve"}))
        monkeypatch.setattr(main, "SessionLocal", factory)
        monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "1")
        monkeypatch.setattr(main.time, "time", lambda: 1800000000)
        main.rate_limit(principal)
        with pytest.raises(HTTPException) as limited:
            main.rate_limit(principal)
        assert limited.value.status_code == 429
        chat_request = ChatRequest(message="cancel PG1", thread_id="pg", request_id=uuid4())
        response = workflows.chat(chat_request, principal)
        assert workflows.chat(chat_request, principal) == response
        root.dispose()  # all pooled connections close; checkpoint must remain in PostgreSQL
        request = ApprovalRequest(thread_id="pg", approval_id=response["approval"]["approval_id"], approved=True)
        with pytest.raises(HTTPException) as denied:
            workflows.decide(request, Principal("bob", frozenset({"orders:approve"})))
        assert denied.value.status_code == 409

        def decide():
            try:
                return workflows.decide(request, principal)["message"]
            except HTTPException as exc:
                return exc.status_code

        with ThreadPoolExecutor(2) as executor:
            results = list(executor.map(lambda _: decide(), range(2)))
        assert sum(isinstance(result, str) and "successfully" in result for result in results) == 1
        assert results.count(409) == 1
        assert "successfully" in workflows.chat(chat_request, principal)["message"]
        with factory() as db:
            from sqlalchemy import select

            assert db.scalar(select(Order.status).where(Order.order_id == "PG1")) == "Cancelled"
    finally:
        with root.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        root.dispose()
