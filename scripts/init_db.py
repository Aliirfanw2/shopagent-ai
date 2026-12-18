"""Explicit schema installation; refuse to silently adopt unowned legacy orders."""

from sqlalchemy import inspect

from app.database.connection import engine, init_db


def main():
    inspector = inspect(engine)
    if "orders" in inspector.get_table_names():
        columns = {c["name"] for c in inspector.get_columns("orders")}
        if "customer_id" not in columns:
            raise SystemExit("Legacy orders require verified ownership migration. See docs/DEPLOYMENT.md")
    init_db()
    print("Schema installed")


if __name__ == "__main__":
    main()
