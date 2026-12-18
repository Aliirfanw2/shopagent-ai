import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import auth, main
from app.database.connection import Base
from app.models.order import Order
from app.services import workflows


@pytest.fixture
def env(tmp_path, monkeypatch):
    engine = create_engine("sqlite:///" + str(tmp_path / "test.db"), connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(workflows, "SessionLocal", factory)
    monkeypatch.setattr(main, "SessionLocal", factory)
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setenv("AUTH_ISSUER", "https://issuer.example/")
    monkeypatch.setenv("AUTH_AUDIENCE", "shopagent")
    monkeypatch.setenv("AUTH_JWKS_URL", "https://issuer.example/jwks")
    monkeypatch.setenv("GROQ_API_KEY", "test-only")
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setattr(
        auth,
        "jwks_client",
        lambda: SimpleNamespace(get_signing_key_from_jwt=lambda token: SimpleNamespace(key=key.public_key())),
    )

    def token(sub="alice", scope="customer", **claims):
        payload = {
            "sub": sub,
            "scope": scope,
            "iss": "https://issuer.example/",
            "aud": "shopagent",
            "iat": int(time.time()),
            "exp": int(time.time()) + 300,
        }
        payload.update(claims)
        return jwt.encode(payload, key, algorithm="RS256")

    with factory.begin() as db:
        db.add_all(
            [
                Order(order_id="ORD1", customer_id="alice", status="Processing"),
                Order(order_id="ORD2", customer_id="bob", status="Processing"),
                Order(order_id="ORD3", customer_id="alice", status="Shipped"),
            ]
        )
    with TestClient(main.app) as client:
        yield SimpleNamespace(client=client, factory=factory, engine=engine, token=token, key=key)
    engine.dispose()
