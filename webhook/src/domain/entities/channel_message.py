"""Channel-agnostic message entities."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from src.domain.value_objects.channel_type import ChannelType


@dataclass(frozen=True, slots=True)
class ChannelMessage:
    """Normalized incoming message from any channel (WhatsApp, Telegram, Web)."""

    channel: ChannelType
    sender_id: str
    text: str
    thread_id: str
    metadata: dict[str, Any] = field(default_factory=dict)
    received_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.sender_id.strip():
            raise ValueError("sender_id cannot be empty.")
        if not self.thread_id.strip():
            raise ValueError("thread_id cannot be empty.")


@dataclass(frozen=True, slots=True)
class OutboundMessage:
    """Normalized outgoing response to be delivered to a channel."""

    channel: ChannelType
    recipient_id: str
    thread_id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
