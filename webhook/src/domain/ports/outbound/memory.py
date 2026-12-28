"""Outbound port for conversation memory / checkpointing."""

from typing import Any, Protocol


class ConversationMemoryPort(Protocol):
    """Abstraction over LangGraph checkpointers or custom SQL memory stores."""

    def get_checkpointer(self) -> Any: ...

    def get_history(self, thread_id: str) -> list[dict[str, str]]: ...

    def clear(self, thread_id: str) -> None: ...
