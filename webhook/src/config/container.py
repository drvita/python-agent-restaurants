"""Composition root wiring concrete adapters into domain ports."""

import secrets
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from src.adapters.outbound.documents.pypdf_parser import PyPDFParserAdapter
from src.adapters.outbound.llm.gemini_adapter import GeminiAdapter
from src.adapters.outbound.mcp.mcp_client_adapter import MCPClientAdapter
from src.adapters.outbound.memory.factory import build_conversation_memory
from src.adapters.outbound.messaging.meta_whatsapp_client import MetaWhatsAppClient
from src.adapters.outbound.messaging.telegram_bot_client import TelegramBotClient
from src.adapters.outbound.persistence.database import (
    create_db_engine,
    create_session_factory,
    normalize_database_url,
    ping_database,
)
from src.adapters.outbound.persistence.repositories import SqlUnitOfWork
from src.adapters.outbound.storage.local_storage import LocalStorageAdapter
from src.application.harness.runner import AgentHarnessRunner
from src.application.harness.tool_registry import ToolRegistry, register_customer_tools
from src.application.use_cases.manage_knowledge import ManageKnowledgeUseCase
from src.application.use_cases.process_incoming_message import ProcessIncomingMessageUseCase
from src.config.settings import Settings
from src.domain.ports.outbound.llm import LLMProviderPort
from src.domain.ports.outbound.memory import ConversationMemoryPort
from src.domain.ports.outbound.messaging import MessagingGatewayPort


@dataclass
class AppContainer:
    """Holds initialized infrastructure adapters and application use cases."""

    settings: Settings
    database_url: str
    engine: Engine
    session_factory: sessionmaker[Session]
    storage: LocalStorageAdapter
    document_parser: PyPDFParserAdapter
    memory: ConversationMemoryPort
    llm_provider: LLMProviderPort
    tool_registry: ToolRegistry
    mcp_adapter: MCPClientAdapter
    harness_runner: AgentHarnessRunner
    process_message: ProcessIncomingMessageUseCase
    manage_knowledge: ManageKnowledgeUseCase
    whatsapp_client: MessagingGatewayPort
    telegram_client: MessagingGatewayPort
    admin_token_secret: str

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
                "llm_provider": self.llm_provider.provider_name,
                "llm_configured": bool(self.settings.google_api_key),
                "memory_backend": getattr(self.memory, "backend_name", self.settings.database_type),
                "tools_registered": len(self.tool_registry.get_tools()),
            },
        }

    def dispose(self) -> None:
        close_fn = getattr(self.memory, "close", None)
        if callable(close_fn):
            close_fn()
        self.engine.dispose()


def build_container(
    settings: Settings | None = None,
    llm_provider_override: LLMProviderPort | None = None,
    whatsapp_client_override: MessagingGatewayPort | None = None,
    telegram_client_override: MessagingGatewayPort | None = None,
) -> AppContainer:
    """Build the dependency injection container from Settings."""
    resolved = settings or Settings()
    db_url = normalize_database_url(resolved.database_type, resolved.database_url)
    engine = create_db_engine(db_url, echo=resolved.sql_echo)
    session_factory = create_session_factory(engine)
    storage = LocalStorageAdapter(resolved.storage_dir)
    document_parser = PyPDFParserAdapter()

    def uow_factory() -> SqlUnitOfWork:
        return SqlUnitOfWork(session_factory)

    memory = build_conversation_memory(
        database_type=resolved.database_type,
        database_url=db_url,
        session_factory=session_factory,
    )
    llm_provider = llm_provider_override or GeminiAdapter(
        api_key=resolved.google_api_key,
        model=resolved.google_model,
        temperature=resolved.google_temperature,
    )
    tool_registry = ToolRegistry()
    register_customer_tools(tool_registry, uow_factory)
    mcp_adapter = MCPClientAdapter(resolved.mcp_servers_json)

    harness_runner = AgentHarnessRunner(
        llm_provider=llm_provider,
        tool_registry=tool_registry,
        memory=memory,
    )
    process_message = ProcessIncomingMessageUseCase(harness_runner)
    manage_knowledge = ManageKnowledgeUseCase(
        uow_factory=uow_factory,
        storage=storage,
        document_parser=document_parser,
    )
    whatsapp_client = whatsapp_client_override or MetaWhatsAppClient(
        access_token=resolved.whatsapp_access_token,
        phone_number_id=resolved.whatsapp_phone_number_id,
        api_version=resolved.whatsapp_api_version,
    )
    telegram_client = telegram_client_override or TelegramBotClient(
        bot_token=resolved.telegram_bot_token,
    )
    admin_token_secret = resolved.admin_token_secret or secrets.token_hex(32)

    return AppContainer(
        settings=resolved,
        database_url=db_url,
        engine=engine,
        session_factory=session_factory,
        storage=storage,
        document_parser=document_parser,
        memory=memory,
        llm_provider=llm_provider,
        tool_registry=tool_registry,
        mcp_adapter=mcp_adapter,
        harness_runner=harness_runner,
        process_message=process_message,
        manage_knowledge=manage_knowledge,
        whatsapp_client=whatsapp_client,
        telegram_client=telegram_client,
        admin_token_secret=admin_token_secret,
    )
