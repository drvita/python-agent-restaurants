"""Unit tests for SPEC-002: Agent harness, ToolRegistry, MCP, and memory backends."""

import asyncio
from pathlib import Path
from typing import Any

import pytest
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage

from src.adapters.outbound.mcp.mcp_client_adapter import MCPClientAdapter
from src.adapters.outbound.memory.factory import build_conversation_memory
from src.adapters.outbound.memory.postgres_memory import PostgresConversationMemory
from src.adapters.outbound.memory.sql_memory import MySqlConversationMemory
from src.adapters.outbound.memory.sqlite_memory import SqliteConversationMemory
from src.adapters.outbound.persistence.models import Base
from src.adapters.outbound.persistence.seed import seed_menu_from_csv
from src.application.harness.tool_registry import ToolRegistry
from src.config.container import build_container
from src.config.settings import Settings
from src.domain.entities.channel_message import ChannelMessage
from src.domain.entities.knowledge import KnowledgeDocument
from src.domain.value_objects.channel_type import ChannelType
from src.domain.value_objects.knowledge_source_type import KnowledgeSourceType


class _FakeChatModel:
    """Deterministic scripted fake chat model supporting tool calls."""

    def __init__(self, script: list[AIMessage]) -> None:
        self._script = list(script)
        self._idx = 0

    def bind_tools(self, tools: list[Any]) -> "_FakeChatModel":
        return self

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        if self._idx < len(self._script):
            msg = self._script[self._idx]
            self._idx += 1
            return msg
        last_tool = next((m for m in reversed(messages) if isinstance(m, ToolMessage)), None)
        return AIMessage(content=str(last_tool.content) if last_tool else "Listo.")


class _FakeLLMProvider:
    def __init__(self, script: list[AIMessage]) -> None:
        self._model = _FakeChatModel(script)

    @property
    def provider_name(self) -> str:
        return "fake"

    @property
    def model_name(self) -> str:
        return "fake-1"

    def get_chat_model(self) -> Any:
        return self._model


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        database_type="sqlite",
        database_url=f"sqlite:///{(tmp_path / 'harness.sqlite').as_posix()}",
        storage_dir=tmp_path / "uploads",
        menu_csv_path=Path("storage") / "menu.csv",
        mcp_servers_json="",
    )


def test_tool_registry_blocks_admin_tools() -> None:
    registry = ToolRegistry()
    with pytest.raises(ValueError, match="Refusing to register administrative tool"):
        registry.register("delete_knowledge", object())
    with pytest.raises(ValueError, match="Refusing to register administrative tool"):
        registry.register("update_menu", object())


def test_registered_customer_tools_have_no_admin_tools(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    fake_llm = _FakeLLMProvider([])
    container = build_container(settings, llm_provider_override=fake_llm)
    try:
        names = {meta["name"] for meta in container.tool_registry.list_metadata()}
        assert {
            "search_knowledge",
            "search_menu",
            "get_menu_item",
            "get_cart",
            "add_to_cart",
            "remove_from_cart",
            "clear_cart",
            "place_order",
        } == names
    finally:
        container.dispose()


def test_end_to_end_customer_flow_with_fake_llm(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    script = [
        AIMessage(
            content="",
            tool_calls=[
                {"id": "call_1", "name": "search_knowledge", "args": {"query": "horario"}}
            ],
        ),
        AIMessage(content="Abrimos de martes a domingo de 13:00 a 22:00."),
        AIMessage(
            content="",
            tool_calls=[{"id": "call_2", "name": "search_menu", "args": {"query": "Tempura"}}],
        ),
        AIMessage(content="Tenemos Tempura Camarón ID 1."),
        AIMessage(
            content="",
            tool_calls=[
                {"id": "call_3", "name": "add_to_cart", "args": {"item_id": 1, "quantity": 2}}
            ],
        ),
        AIMessage(content="Agregado 2x Tempura Camarón."),
        AIMessage(
            content="",
            tool_calls=[
                {"id": "call_4", "name": "place_order", "args": {"customer_name": "Carlos"}}
            ],
        ),
        AIMessage(content="Pedido confirmado para Carlos."),
    ]
    fake_llm = _FakeLLMProvider(script)
    container = build_container(settings, llm_provider_override=fake_llm)
    Base.metadata.create_all(container.engine)
    try:
        seed_menu_from_csv(container.create_uow(), settings.menu_csv_path)
        with container.create_uow() as uow:
            uow.knowledge.create(
                KnowledgeDocument(
                    title="Horarios",
                    source_type=KnowledgeSourceType.NOTE,
                    content="Abrimos de martes a domingo de 13:00 a 22:00.",
                )
            )
            uow.commit()

        r1 = container.process_message.execute(
            ChannelMessage(
                channel=ChannelType.WEB,
                sender_id="user-1",
                thread_id="user-1",
                text="¿Qué horario tienen?",
            )
        )
        assert r1.thread_id == "web_user-1"
        assert "13:00" in r1.text

        r2 = container.process_message.execute(
            ChannelMessage(
                channel=ChannelType.WEB,
                sender_id="user-1",
                thread_id="user-1",
                text="Muéstrame Tempura",
            )
        )
        assert "Tempura" in r2.text

        r3 = container.process_message.execute(
            ChannelMessage(
                channel=ChannelType.WEB,
                sender_id="user-1",
                thread_id="user-1",
                text="Agrega 2 Tempura Camarón",
            )
        )
        assert "Agregado" in r3.text

        # Ensure thread isolation: user-2 has an empty cart
        with container.create_uow() as uow:
            assert uow.carts.get_cart("web_user-2").is_empty
            assert uow.carts.get_cart("web_user-1").item_count == 2

        r4 = container.process_message.execute(
            ChannelMessage(
                channel=ChannelType.WEB,
                sender_id="user-1",
                thread_id="user-1",
                text="Confirmo mi pedido a nombre de Carlos",
            )
        )
        assert "Carlos" in r4.text

        with container.create_uow() as uow:
            assert uow.carts.get_cart("web_user-1").is_empty
            orders = uow.orders.list_by_thread("web_user-1")
            assert len(orders) == 1
            assert orders[0].customer_name == "Carlos"
    finally:
        container.dispose()


def test_mcp_adapter_graceful_degradation() -> None:
    registry = ToolRegistry()
    empty_adapter = MCPClientAdapter("")
    assert asyncio.run(empty_adapter.load_into_registry(registry)) == 0

    bad_json_adapter = MCPClientAdapter("{invalid-json")
    assert asyncio.run(bad_json_adapter.load_into_registry(registry)) == 0

    missing_lib_adapter = MCPClientAdapter('{"demo": {"url": "http://localhost:9999/mcp"}}')
    assert asyncio.run(missing_lib_adapter.load_into_registry(registry)) == 0


def test_memory_factory_selects_backend(tmp_path: Path) -> None:
    sqlite_mem = build_conversation_memory(
        "sqlite", f"sqlite:///{(tmp_path / 'mem.sqlite').as_posix()}", None  # type: ignore[arg-type]
    )
    assert isinstance(sqlite_mem, SqliteConversationMemory)
    sqlite_mem.close()

    pg_mem = build_conversation_memory(
        "postgres", "postgresql+psycopg://u:p@localhost:5432/db", None  # type: ignore[arg-type]
    )
    assert isinstance(pg_mem, PostgresConversationMemory)

    mysql_mem = build_conversation_memory(
        "mysql", "mysql+pymysql://u:p@localhost:3306/db", None  # type: ignore[arg-type]
    )
    assert isinstance(mysql_mem, MySqlConversationMemory)
