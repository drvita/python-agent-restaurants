"""Inbound ports (use case interfaces driven by inbound adapters)."""

from src.domain.ports.inbound.health import HealthCheckPort
from src.domain.ports.inbound.knowledge import ManageKnowledgePort
from src.domain.ports.inbound.messaging import ProcessIncomingMessagePort

__all__ = [
    "HealthCheckPort",
    "ManageKnowledgePort",
    "ProcessIncomingMessagePort",
]
