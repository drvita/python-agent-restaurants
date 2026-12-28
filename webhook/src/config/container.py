"""Composition root wiring concrete adapters into domain ports."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from src.adapters.outbound.documents.pypdf_parser import PyPDFParserAdapter
from src.adapters.outbound.persistence.database import (
    create_db_engine,
    create_session_factory,
    normalize_database_url,
    ping_database,
)
from src.adapters.outbound.persistence.repositories import SqlUnitOfWork
from src.adapters.outbound.storage.local_storage import LocalStorageAdapter
from src.config.settings import Settings


@dataclass
class AppContainer:
    """Holds initialized infrastructure adapters and factories for the service."""

    settings: Settings
    database_url: str
    engine: Engine
    session_factory: sessionmaker[Session]
    storage: LocalStorageAdapter
    document_parser: PyPDFParserAdapter

    def create_uow(self) -> SqlUnitOfWork:
        return SqlUnitOfWork(self.session_factory)

    def check_health(self) -> dict[str, Any]:
        db_ok, db_detail = ping_database(self.engine)
        return {
            "status": "ok" if db_ok else "degraded",
            "service": self.settings.app_name,
            "environment": self.settings.app_env,
            "database": {
                "type": self.settings.database_type,
                "status": "ok" if db_ok else "error",
                "detail": db_detail,
            },
            "harness": {
                "llm_provider": self.settings.llm_provider,
                "llm_configured": bool(self.settings.google_api_key),
            },
        }

    def dispose(self) -> None:
        self.engine.dispose()


def build_container(settings: Settings | None = None) -> AppContainer:
    """Build the dependency injection container from Settings."""
    resolved = settings or Settings()
    db_url = normalize_database_url(resolved.database_type, resolved.database_url)
    engine = create_db_engine(db_url, echo=resolved.sql_echo)
    session_factory = create_session_factory(engine)
    storage = LocalStorageAdapter(resolved.storage_dir)
    document_parser = PyPDFParserAdapter()
    return AppContainer(
        settings=resolved,
        database_url=db_url,
        engine=engine,
        session_factory=session_factory,
        storage=storage,
        document_parser=document_parser,
    )
