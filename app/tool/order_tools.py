"""Model-visible schemas contain no identity or approval authority."""

from langchain_core.tools import tool


@tool
def get_order_status(order_id: str) -> str:
    """Read an authenticated customer's order status."""
    raise RuntimeError("Use authenticated dispatcher")


@tool
def cancel_order(order_id: str) -> str:
    """Request human approval to cancel an authenticated customer's processing order."""
    raise RuntimeError("Use authenticated dispatcher")
