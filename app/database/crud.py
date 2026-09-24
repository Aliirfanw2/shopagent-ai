"""Small persistence operations used by the order service."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.order import Order


def get_order(db: Session, order_id: str) -> Order | None:
	"""Return an order by its public order ID."""

	return db.scalar(select(Order).where(Order.order_id == order_id))


def create_order(db: Session, order_id: str, status: str = "Processing") -> Order:
	"""Create and commit a new order."""

	order = Order(order_id=order_id, status=status)
	db.add(order)
	db.commit()
	db.refresh(order)
	return order


def delete_order(db: Session, order: Order) -> None:
	"""Delete an order and commit the change."""

	db.delete(order)
	db.commit()
