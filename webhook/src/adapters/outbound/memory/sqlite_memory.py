"""SQLite ConversationMemoryPort adapter backed by LangGraph SqliteSaver."""

import sqlite3
from pathlib import Path
from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver


class SqliteConversationMemory:
    """Persists LangGraph checkpoints in SQLite."""

    def __init__(self, database_url: str) -> None:
        raw_path = database_url.removeprefix("sqlite:///")
        if raw_path in {"", ":memory:", "sqlite://"}:
            self._db_path = ":memory:"
        else:
            path = Path(raw_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            self._db_path = str(path)
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._saver = SqliteSaver(self._conn)
        self._saver.setup()

    @property
    def backend_name(self) -> str:
        return "sqlite"

    def get_checkpointer(self) -> Any:
        return self._saver

    def get_history(self, thread_id: str) -> list[dict[str, str]]:
        state = self._saver.get_tuple({"configurable": {"thread_id": thread_id}})
        if state is None:
            return []
        messages = state.checkpoint.get("channel_values", {}).get("messages", [])
        return [
            {"role": type(msg).__name__, "content": str(getattr(msg, "content", ""))}
            for msg in messages
        ]

    def clear(self, thread_id: str) -> None:
        self._saver.delete_thread(thread_id)

    def close(self) -> None:
        self._conn.close()
