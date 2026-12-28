"""PostgreSQL ConversationMemoryPort adapter backed by LangGraph PostgresSaver."""

from typing import Any

from langgraph.checkpoint.postgres import PostgresSaver


class PostgresConversationMemory:
    """Persists LangGraph checkpoints in PostgreSQL."""

    def __init__(self, database_url: str) -> None:
        # psycopg accepts postgresql:// (strip SQLAlchemy +psycopg suffix if present)
        self._conn_url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
        self._cm: Any = None
        self._saver: PostgresSaver | None = None

    @property
    def backend_name(self) -> str:
        return "postgres"

    def _ensure_saver(self) -> PostgresSaver:
        if self._saver is None:
            self._cm = PostgresSaver.from_conn_string(self._conn_url)
            self._saver = self._cm.__enter__()
            self._saver.setup()
        return self._saver

    def get_checkpointer(self) -> Any:
        return self._ensure_saver()

    def get_history(self, thread_id: str) -> list[dict[str, str]]:
        saver = self._ensure_saver()
        state = saver.get_tuple({"configurable": {"thread_id": thread_id}})
        if state is None:
            return []
        messages = state.checkpoint.get("channel_values", {}).get("messages", [])
        return [
            {"role": type(msg).__name__, "content": str(getattr(msg, "content", ""))}
            for msg in messages
        ]

    def clear(self, thread_id: str) -> None:
        saver = self._ensure_saver()
        saver.delete_thread(thread_id)

    def close(self) -> None:
        if self._cm is not None:
            self._cm.__exit__(None, None, None)
            self._cm = None
            self._saver = None
