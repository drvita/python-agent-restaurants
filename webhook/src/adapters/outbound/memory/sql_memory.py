"""Generic SQL (MySQL-compatible) ConversationMemoryPort adapter."""

import json
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from src.adapters.outbound.persistence.models import ConversationCheckpointModel


class MySqlConversationMemory:
    """Stores serialized checkpoint snapshots in conversation_checkpoints table."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._saver = InMemorySaver()

    @property
    def backend_name(self) -> str:
        return "mysql"

    def get_checkpointer(self) -> Any:
        return self._saver

    def record_snapshot(self, thread_id: str, checkpoint_id: str, role: str, payload: Any) -> None:
        serialized = json.dumps(payload, ensure_ascii=False, default=str)
        with self._session_factory() as session:
            session.add(
                ConversationCheckpointModel(
                    thread_id=thread_id,
                    checkpoint_id=checkpoint_id,
                    role=role,
                    payload=serialized,
                )
            )
            session.commit()

    def get_history(self, thread_id: str) -> list[dict[str, str]]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(ConversationCheckpointModel)
                .where(ConversationCheckpointModel.thread_id == thread_id)
                .order_by(ConversationCheckpointModel.created_at.asc())
            ).all()
            return [{"role": row.role, "content": row.payload} for row in rows]

    def clear(self, thread_id: str) -> None:
        with self._session_factory() as session:
            session.execute(
                delete(ConversationCheckpointModel).where(
                    ConversationCheckpointModel.thread_id == thread_id
                )
            )
            session.commit()
        self._saver.delete_thread(thread_id)

    def close(self) -> None:
        return None
