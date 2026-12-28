"""Outbound ports (driven contracts implemented by outbound adapters)."""

from src.domain.ports.outbound.documents import DocumentParserPort
from src.domain.ports.outbound.llm import LLMProviderPort
from src.domain.ports.outbound.memory import ConversationMemoryPort
from src.domain.ports.outbound.messaging import MessagingGatewayPort
from src.domain.ports.outbound.repositories import (
    CartRepository,
    KnowledgeRepository,
    MenuRepository,
    OrderRepository,
    UnitOfWorkPort,
)
from src.domain.ports.outbound.storage import StoragePort
from src.domain.ports.outbound.tools import ToolRegistryPort

__all__ = [
    "CartRepository",
    "ConversationMemoryPort",
    "DocumentParserPort",
    "KnowledgeRepository",
    "LLMProviderPort",
    "MenuRepository",
    "MessagingGatewayPort",
    "OrderRepository",
    "StoragePort",
    "ToolRegistryPort",
    "UnitOfWorkPort",
]
