"""Factory selecting ConversationMemoryPort adapter based on DATABASE_TYPE."""

from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from src.adapters.outbound.memory.postgres_memory import PostgresConversationMemory
from src.adapters.outbound.memory.sql_memory import MySqlConversationMemory
from src.adapters.outbound.memory.sqlite_memory import SqliteConversationMemory


def build_conversation_memory(
    database_type: str,
    database_url: str,
    session_factory: sessionmaker[Session],
) -> Any:
    """Instantiate the matching conversation memory backend for sqlite/postgres/mysql."""
    db_type = database_type.strip().lower()
    if db_type == "sqlite":
        return SqliteConversationMemory(database_url)
    if db_type in {"postgres", "postgresql"}:
        return PostgresConversationMemory(database_url)
    if db_type == "mysql":
        return MySqlConversationMemory(session_factory)
    raise ValueError(f"Unsupported DATABASE_TYPE for conversation memory: {database_type!r}")
