"""Transactional checkpoints. No graph resume or direct cancellation bypass exists."""

import hashlib
import json
import re
import time
import uuid

from fastapi import HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.agent.graph import plan
from app.database.connection import SessionLocal
from app.models.order import Order
from app.models.workflow import Workflow
from app.rag.policy_tool import search_policy
from app.services.order_service import owned_order
from app.telemetry import count, workflow_event

TTL = 900


def chat(request, principal):
    digest = hashlib.sha256(request.message.encode()).hexdigest()
    checkpoint_id = str(uuid.uuid4())
    with SessionLocal.begin() as db:
        insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
        claim = (
            insert(Workflow)
            .values(
                id=checkpoint_id,
                customer_id=principal.customer_id,
                thread_id=request.thread_id,
                request_id=str(request.request_id),
                request_hash=digest,
                state="running",
                expires_at=int(time.time()) + TTL,
            )
        )
        # Recover an abandoned reservation after its lease. The new primary key
        # fences out the original worker if it returns after recovery.
        claim = claim.on_conflict_do_update(
            index_elements=["customer_id", "thread_id", "request_id"],
            set_={"id": checkpoint_id, "expires_at": claim.excluded.expires_at},
            where=(Workflow.state == "running")
            & (Workflow.expires_at <= int(time.time()))
            & (Workflow.request_hash == digest),
        )
        if db.execute(claim.returning(Workflow.id)).scalar_one_or_none() is None:
            previous = db.scalar(
                select(Workflow).where(
                    Workflow.customer_id == principal.customer_id,
                    Workflow.thread_id == request.thread_id,
                    Workflow.request_id == str(request.request_id),
                )
            )
            if previous is None or previous.request_hash != digest:
                raise HTTPException(409, "Request ID was already used for different content")
            if previous.state == "pending" and previous.expires_at <= int(time.time()):
                raise HTTPException(409, "Approval expired")
            if previous.response:
                return json.loads(previous.response)
            raise HTTPException(409, "Request already in progress; check pending state and retry the same request")
    try:
        return complete_chat(request, principal, checkpoint_id)
    except Exception:
        # Only release this attempt if its effects have not committed.
        try:
            with SessionLocal.begin() as db:
                db.execute(delete(Workflow).where(Workflow.id == checkpoint_id, Workflow.state == "running"))
        except Exception:
            count("workflow_reservation_cleanup_failed")
        workflow_event(checkpoint_id, "chat", "failed")
        raise


def complete_chat(request, principal, checkpoint_id):
    # External calls never hold a database transaction or perform a mutation.
    message = request.message.strip()
    if message.casefold() == "/support":
        action = None
        fallback = (
            "Contact ShopAgent customer support for human help. Include your order ID if relevant. "
            "This chat has not opened a support ticket."
        )
    else:
        fallback = "Please provide an order ID or a policy question. Type /support for human help."
        if match := re.fullmatch(r"/status\s+([A-Za-z0-9][A-Za-z0-9_-]{0,49})", message, re.IGNORECASE):
            action = ("get_order_status", match[1])
        elif message.casefold().rstrip("?") in {"any update", "what about my order", "where is it", "status again"}:
            order_id = recent_order(principal.customer_id, request.thread_id)
            action = ("get_order_status", order_id) if order_id else None
        else:
            action = plan(request.message)
    response = {"thread_id": request.thread_id, "message": fallback}
    policy_result = search_policy.invoke({"question": action[1]}) if action and action[0] == "search_policy" else None
    with SessionLocal.begin() as db:
        # Acquire the write transaction before reading, avoiding SQLite read-to-write upgrades.
        claimed = db.execute(
            update(Workflow).where(Workflow.id == checkpoint_id, Workflow.state == "running").values(state="running")
        )
        checkpoint = db.get(Workflow, checkpoint_id)
        if claimed.rowcount != 1 or checkpoint is None:
            raise HTTPException(409, "Workflow unavailable")
        if action:
            name, argument = action
            if name not in {"search_policy", "get_order_status", "cancel_order"}:
                raise ValueError("Invalid dispatch operation")
            if name == "search_policy":
                response["message"] = policy_result
            else:
                order = owned_order(db, argument, principal.customer_id)
                if name == "get_order_status":
                    checkpoint.operation = "get_order_status"
                    checkpoint.order_id = order.order_id
                    response["message"] = f"Order {order.order_id}: {order.status}"
                elif order.status != "Processing":
                    response["message"] = "Order cannot be cancelled in its current status."
                else:
                    checkpoint.operation = "cancel_order"
                    checkpoint.order_id = order.order_id
                    checkpoint.state = "pending"
                    response.update(
                        message=None,
                        approval_required=True,
                        approval={
                            "approval_id": checkpoint.id,
                            "action": "cancel_order",
                            "order_id": order.order_id,
                            "expires_at": checkpoint.expires_at,
                            "message": f"Cancellation of {order.order_id} requires an authorized human reviewer.",
                        },
                    )
        if checkpoint.state == "running":
            checkpoint.state = "complete"
        checkpoint.response = json.dumps(response)
    operation = action[0] if action else "guidance"
    count(f"tool_{operation}")
    if response.get("approval_required"):
        count("approval_pending")
    workflow_event(checkpoint_id, operation, "pending" if response.get("approval_required") else "complete")
    return response


def recent_order(customer_id: str, thread_id: str) -> str | None:
    """Summarize recent verified reads to a single order reference, never a cached status."""
    with SessionLocal() as db:
        recent = db.scalars(
            select(Workflow.order_id)
            .where(
                Workflow.customer_id == customer_id,
                Workflow.thread_id == thread_id,
                Workflow.operation == "get_order_status",
                Workflow.state == "complete",
                Workflow.expires_at > int(time.time()) + TTL - 3600,
            )
            .order_by(Workflow.expires_at.desc(), Workflow.id.desc())
            .limit(3)
        ).all()
        return recent[0] if recent and len(set(recent)) == 1 else None


def decide(request, principal):
    now = int(time.time())
    with SessionLocal.begin() as db:
        # Compare-and-set consumes the capability once, across processes/workers.
        result = db.execute(
            update(Workflow)
            .where(
                Workflow.id == str(request.approval_id),
                Workflow.customer_id == principal.customer_id,
                Workflow.thread_id == request.thread_id,
                Workflow.state == "pending",
                Workflow.operation == "cancel_order",
                Workflow.expires_at > now,
            )
            .values(state="approved" if request.approved else "rejected", decided_by=principal.customer_id)
        )
        if result.rowcount != 1:
            raise HTTPException(409, "No matching unexpired approval is pending")
        checkpoint = db.get(Workflow, str(request.approval_id))
        if checkpoint is None or checkpoint.expires_at <= int(time.time()):
            raise HTTPException(409, "Approval expired")
        message = "Cancellation rejected. Your order was not cancelled."
        if request.approved:
            changed = db.execute(
                update(Order)
                .where(
                    Order.order_id == checkpoint.order_id,
                    Order.customer_id == principal.customer_id,
                    Order.status == "Processing",
                )
                .values(status="Cancelled")
            )
            message = (
                f"Order {checkpoint.order_id} has been cancelled successfully."
                if changed.rowcount == 1
                else "Order cannot be cancelled in its current status."
            )
        response = {"thread_id": request.thread_id, "message": message}
        checkpoint.response = json.dumps(response)
    outcome = "approved" if request.approved else "rejected"
    count(f"approval_{outcome}")
    if request.approved:
        count("cancellation_applied" if changed.rowcount == 1 else "cancellation_no_change")
    workflow_event(str(request.approval_id), "cancel_order", outcome)
    return response
