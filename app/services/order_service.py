"""All order reads require a trusted customer; mutation requires a claimed checkpoint."""

import re

from fastapi import HTTPException
from sqlalchemy import select

from app.models.order import Order

ORDER_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,49}$")


def owned_order(db, order_id: str, customer_id: str):
    if not isinstance(order_id, str) or not ORDER_ID_PATTERN.fullmatch(order_id):
        raise HTTPException(422, "Invalid order ID")
    order = db.scalar(select(Order).where(Order.order_id == order_id, Order.customer_id == customer_id))
    if order is None:
        raise HTTPException(404, "Order not found")
    return order


def get_order_status(db, order_id: str, customer_id: str) -> str:
    return owned_order(db, order_id, customer_id).status
