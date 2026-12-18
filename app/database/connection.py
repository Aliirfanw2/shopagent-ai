"""SQLAlchemy engine, model registry, and session management."""

from collections.abc import Generator
from time import monotonic

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings
from app.telemetry import count, elapsed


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
    echo=False,
    connect_args={"check_same_thread": False}
    if database_url.startswith("sqlite")
    else {"connect_timeout": 5, "options": "-c statement_timeout=10000 -c lock_timeout=5000"},
    **(
        {}
        if database_url in {"sqlite://", "sqlite:///:memory:", "sqlite+pysqlite://", "sqlite+pysqlite:///:memory:"}
        else {"pool_timeout": 5}
    ),
    pool_pre_ping=not database_url.startswith("sqlite"),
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
    from app.models import order, workflow  # noqa: F401

    if engine.dialect.name == "sqlite" and engine.url.database not in (None, "", ":memory:"):
        # Set at explicit install time. WAL persists on the file and avoids reader/writer lock contention.
        with engine.connect() as connection:
            result = connection.exec_driver_sql("PRAGMA journal_mode=WAL").scalar_one()
            if result != "wal":
                raise RuntimeError("The SQLite database could not enable WAL")
    Base.metadata.create_all(bind=engine)


@event.listens_for(engine, "before_cursor_execute")
def query_started(conn, cursor, statement, parameters, context, executemany):
    context.shopagent_started = monotonic()


@event.listens_for(engine, "after_cursor_execute")
def query_finished(conn, cursor, statement, parameters, context, executemany):
    elapsed("database_statement", context.shopagent_started)


@event.listens_for(engine, "handle_error")
def query_failed(context):
    count("database_error")
