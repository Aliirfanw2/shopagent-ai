"""Authenticated API with transactional approvals and safe operational boundaries."""

import asyncio
import hashlib
import json
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import case, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app import telemetry
from app.auth import Principal, approver, authenticate, customer
from app.database.connection import SessionLocal, engine
from app.models.order import Order
from app.models.workflow import RateWindow, Workflow
from app.schemas import ApprovalRequest, ChatRequest, ChatResponse
from app.services import workflows

logger = logging.getLogger("shopagent")


@asynccontextmanager
async def lifespan(app):
    # Schema changes are an explicit deployment step, never an implicit migration.
    try:
        yield
    finally:
        await asyncio.to_thread(engine.dispose)


app = FastAPI(title="ShopAgent API", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


class BodyLimitMiddleware:
    """Bound actual streamed bytes, including requests without Content-Length."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        chunks, total = [], 0
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            total += len(event.get("body", b""))
            if total > 16384:
                return await JSONResponse({"detail": "Request body too large"}, status_code=413)(scope, receive, send)
            chunks.append(event.get("body", b""))
            if not event.get("more_body", False):
                break
        delivered = False

        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": b"".join(chunks), "more_body": False}

        await self.app(scope, replay, send)


app.add_middleware(BodyLimitMiddleware)


@app.middleware("http")
async def safe_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())
    token = telemetry.request_id.set(request_id)
    started = time.monotonic()
    try:
        async with asyncio.timeout(30):
            response = await call_next(request)
    except TimeoutError:
        response = JSONResponse({"detail": "Request timed out; check pending state before retrying"}, status_code=504)
    except Exception as exc:
        # No exception strings, request content, tokens, or URLs enter logs.
        logger.error(json.dumps({"event": "request_failed", "id": request_id, "type": type(exc).__name__}))
        response = JSONResponse({"detail": "Service temporarily unavailable"}, status_code=503)
    finally:
        telemetry.request_id.reset(token)
    route = request.scope.get("route")
    route_name = route.name if route is not None else "unmatched"
    telemetry.count(f"api_{route_name}_{response.status_code // 100}xx")
    telemetry.elapsed(f"api_{route_name}", started)
    response.headers["X-Request-ID"] = request_id
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    logger.info(
        json.dumps(
            {
                "event": "request",
                "id": request_id,
                "status": response.status_code,
                "duration_ms": round((time.monotonic() - started) * 1000),
            }
        )
    )
    return response


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse({"detail": "Invalid request fields"}, status_code=422)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        if not all(os.getenv(k) for k in ("AUTH_ISSUER", "AUTH_AUDIENCE", "AUTH_JWKS_URL", "GROQ_API_KEY")):
            raise ValueError("Missing configuration")
        with engine.connect() as connection:
            for model in (Order, RateWindow, Workflow):
                connection.execute(select(model).limit(0))
        from app.rag.loader import load_documents

        load_documents()
    except Exception as exc:
        telemetry.count("readiness_failure")
        raise HTTPException(503, "Service is not ready") from exc
    return {"status": "ready", "provider_probe": "not_performed"}


def rate_limit(principal: Principal):
    key = hashlib.sha256(principal.customer_id.encode()).hexdigest()
    window = int(time.time()) // 60
    limit = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
    if limit < 1:
        raise HTTPException(503, "Rate limit configuration is invalid")
    with SessionLocal.begin() as db:
        insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
        stmt = insert(RateWindow).values(key=key, window=window, count=1)
        result = db.execute(
            stmt.on_conflict_do_update(
                index_elements=["key"],
                set_={"window": window, "count": case((RateWindow.window < window, 1), else_=RateWindow.count + 1)},
                where=(RateWindow.window < window) | ((RateWindow.window == window) & (RateWindow.count < limit)),
            ).returning(RateWindow.count)
        )
        if result.scalar_one_or_none() is None:
            retry_after = 60 - int(time.time()) % 60
            raise HTTPException(429, "Rate limit exceeded", headers={"Retry-After": str(retry_after)})


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest, principal: Principal = Depends(customer)):
    rate_limit(principal)
    return workflows.chat(request, principal)


@app.post("/api/chat/approve", response_model=ChatResponse)
def approve(request: ApprovalRequest, principal: Principal = Depends(approver)):
    rate_limit(principal)
    return workflows.decide(request, principal)


@app.get("/api/chat/{thread_id}/pending", response_model=list[ChatResponse])
def pending(thread_id: str = Path(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$"), principal: Principal = Depends(customer)):
    rate_limit(principal)
    with SessionLocal() as db:
        checkpoints = db.scalars(
            select(workflows.Workflow)
            .where(
                workflows.Workflow.customer_id == principal.customer_id,
                workflows.Workflow.thread_id == thread_id,
                workflows.Workflow.state == "pending",
                workflows.Workflow.expires_at > int(time.time()),
            )
            .limit(20)
        )
        return [json.loads(checkpoint.response) for checkpoint in checkpoints]


@app.get("/metrics")
def metrics(principal: Principal = Depends(authenticate)):
    if "ops:metrics" not in principal.scopes:
        raise HTTPException(403, "Operations metrics scope required")
    result = telemetry.snapshot()
    try:
        input_rate = float(os.getenv("MODEL_INPUT_USD_PER_MILLION", "nan"))
        output_rate = float(os.getenv("MODEL_OUTPUT_USD_PER_MILLION", "nan"))
        if all(0 <= rate < float("inf") for rate in (input_rate, output_rate)):
            counts = result["counters"]
            result["estimated_model_usd"] = (
                counts.get("model_input_tokens", 0) * input_rate + counts.get("model_output_tokens", 0) * output_rate
            ) / 1_000_000
    except ValueError:
        pass
    return result
