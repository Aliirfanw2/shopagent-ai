"""Business rules for customer order operations."""

from app.database.connection import SessionLocal
from app.database.crud import create_order, delete_order, get_order


def get_order_status(order_id: str) -> str:
	"""Look up an order status, returning the user-facing result."""

	with SessionLocal() as db:
		order = get_order(db, order_id)
		return order.status if order else "Order not found"


def cancel_order(order_id: str) -> str:
	"""Cancel an order only while it is still processing."""

	with SessionLocal() as db:
		order = get_order(db, order_id)
		if order is None:
			return "Order not found"
		if order.status == "Shipped":
			return "Order cannot be cancelled because it has already been shipped."
		if order.status == "Delivered":
			return "Order cannot be cancelled because it has already been delivered."
		if order.status == "Processing":
			delete_order(db, order)
			return f"Order {order_id} has been cancelled successfully."
		return "Order cannot be cancelled."


def add_order(order_id: str, status: str = "Processing") -> str:
	"""Create an order unless the public ID is already in use."""

	with SessionLocal() as db:
		if get_order(db, order_id) is not None:
			return "Order already exists."
		create_order(db, order_id, status)
		return f"Order {order_id} has been added successfully."
