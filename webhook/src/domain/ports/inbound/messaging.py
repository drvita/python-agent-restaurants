"""Inbound port for processing normalized incoming messages."""

from typing import Protocol

from src.domain.entities.channel_message import ChannelMessage, OutboundMessage


class ProcessIncomingMessagePort(Protocol):
    """Handles a normalized message from any channel and produces a reply."""

    def execute(self, message: ChannelMessage) -> OutboundMessage: ...
