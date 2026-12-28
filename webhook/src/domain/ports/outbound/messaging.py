"""Outbound port for delivering messages to external channels."""

from typing import Protocol

from src.domain.entities.channel_message import OutboundMessage


class MessagingGatewayPort(Protocol):
    """Sends outbound replies to WhatsApp Cloud API, Telegram, etc."""

    async def send(self, message: OutboundMessage) -> bool: ...
