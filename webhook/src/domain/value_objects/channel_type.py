"""Supported inbound/outbound messaging channel types."""

from enum import StrEnum


class ChannelType(StrEnum):
    """Canonical messaging channels handled by the harness."""

    WHATSAPP = "whatsapp"
    TELEGRAM = "telegram"
    WEB = "web"
