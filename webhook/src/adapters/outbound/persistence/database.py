"""SQLAlchemy engine and session factory builder (no side effects at import time)."""

from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

SUPPORTED_DATABASE_TYPES = {"sqlite", "postgres", "postgresql", "mysql"}


def normalize_database_url(database_type: str, database_url: str | None = None) -> str:
    """Resolve and normalize SQLAlchemy URL for sqlite, postgres, or mysql."""
    db_type = database_type.strip().lower()
    if db_type not in SUPPORTED_DATABASE_TYPES:
        raise ValueError(
            f"Unsupported DATABASE_TYPE={database_type!r}. "
            f"Expected one of: {sorted(SUPPORTED_DATABASE_TYPES)}"
        )

    if database_url and database_url.strip():
        url = database_url.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        if url.startswith("mysql://"):
            return url.replace("mysql://", "mysql+pymysql://", 1)
        return url

    if db_type == "sqlite":
        default_path = Path("storage") / "demo.sqlite"
        return f"sqlite:///{default_path.as_posix()}"

    raise ValueError(f"DATABASE_URL is required when DATABASE_TYPE={db_type!r}.")


def create_db_engine(database_url: str, echo: bool = False) -> Engine:
    """Create a configured SQLAlchemy 2.0 Engine without opening connections immediately."""
    kwargs: dict[str, Any] = {"echo": echo, "future": True}
    if database_url.startswith("sqlite"):
        if database_url not in {"sqlite://", "sqlite:///:memory:"}:
            raw_path = database_url.removeprefix("sqlite:///")
            if raw_path and raw_path != ":memory:":
                Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_pre_ping"] = True
    return create_engine(database_url, **kwargs)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a sessionmaker bound to the provided engine."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def ping_database(engine: Engine) -> tuple[bool, str]:
    """Execute a lightweight SELECT 1 connectivity check."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "ok"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
