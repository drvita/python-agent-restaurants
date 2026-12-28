"""Outbound port for agent tool registries (native + MCP)."""

from typing import Any, Protocol


class ToolRegistryPort(Protocol):
    """Registers and exposes customer-only tools for the agent harness."""

    def register(self, name: str, tool: Any, source: str = "native") -> None: ...

    def get_tools(self) -> list[Any]: ...

    def list_metadata(self) -> list[dict[str, str]]: ...
