"""Optional MCP client adapter loading external tools from MCP_SERVERS_JSON."""

import json
import logging
from typing import Any

from src.domain.ports.outbound.tools import ToolRegistryPort

logger = logging.getLogger(__name__)


class MCPClientAdapter:
    """Connects to optional external MCP servers and registers their tools safely."""

    def __init__(self, servers_json: str | None = None) -> None:
        self._servers_json = (servers_json or "").strip()

    def parse_servers_config(self) -> dict[str, Any]:
        """Parse MCP_SERVERS_JSON safely, returning an empty dict if unset or invalid."""
        if not self._servers_json:
            return {}
        try:
            parsed = json.loads(self._servers_json)
            if isinstance(parsed, dict):
                return parsed
            logger.warning("MCP_SERVERS_JSON must be a JSON object; ignoring.")
            return {}
        except json.JSONDecodeError as exc:
            logger.warning("Invalid MCP_SERVERS_JSON (%s); continuing without MCP tools.", exc)
            return {}

    async def load_into_registry(self, registry: ToolRegistryPort) -> int:
        """Load tools from configured MCP servers; degrade gracefully on any failure."""
        config = self.parse_servers_config()
        if not config:
            return 0

        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient  # type: ignore
        except ImportError:
            logger.warning(
                "MCP servers configured but 'langchain-mcp-adapters' is not installed; skipping."
            )
            return 0

        loaded = 0
        try:
            client = MultiServerMCPClient(config)
            tools = await client.get_tools()
            for mcp_tool in tools:
                name = getattr(mcp_tool, "name", None) or repr(mcp_tool)
                try:
                    registry.register(name, mcp_tool, source="mcp")
                    loaded += 1
                except ValueError as exc:
                    logger.warning("Skipped disallowed MCP tool %r: %s", name, exc)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to connect to MCP servers (%s); continuing without MCP.", exc)
        return loaded
