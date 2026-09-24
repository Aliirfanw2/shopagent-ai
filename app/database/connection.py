"""SQLAlchemy engine, model registry, and session management."""

from collections.abc import Generator

from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
	"""Base class inherited by every database model."""


# psycopg is the PostgreSQL driver. SQLite remains the default for local setup.
database_url = settings.database_url
if database_url.startswith("postgres://"):
	database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
elif database_url.startswith("postgresql://"):
	database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)

engine = create_engine(
	database_url,
	echo=settings.sql_echo,
	connect_args={"check_same_thread": False} if database_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
	"""Yield one session and always close it after the operation finishes."""

	db = SessionLocal()
	try:
		yield db
	finally:
		db.close()


def init_db() -> None:
	"""Create tables that are declared in the model registry."""

	# Import models before create_all so SQLAlchemy knows every table.
	from app.models.order import Order

	Base.metadata.create_all(bind=engine)

	# Keep the sample orders available on a fresh local database.
	with SessionLocal() as db:
		if db.scalar(select(Order.id).limit(1)) is None:
			db.add_all(
				[
					Order(order_id="ORD123", status="Shipped"),
					Order(order_id="ORD456", status="Processing"),
					Order(order_id="ORD789", status="Delivered"),
				]
			)
			db.commit()
