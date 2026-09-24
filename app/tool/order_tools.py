from langchain.tools import tool

from app.services.order_service import (
    add_order as add_order_service,
    cancel_order as cancel_order_service,
    get_order_status as get_order_status_service,
)


@tool
def get_order_status(order_id: str) -> str:
    """Get the current status of a customer's order using the order ID."""

    return get_order_status_service(order_id)


@tool
def cancel_order(order_id: str) -> str:
    """Cancel a customer's order using the order ID."""

    return cancel_order_service(order_id)


@tool
def add_order(order_id: str, status: str = "Processing") -> str:
    """Add a new customer order with its order ID and status."""

    return add_order_service(order_id, status)