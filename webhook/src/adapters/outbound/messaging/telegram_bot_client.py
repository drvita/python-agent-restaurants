"""Telegram Bot API outbound messaging client."""

import logging

import httpx

from src.domain.entities.channel_message import OutboundMessage

logger = logging.getLogger(__name__)


class TelegramBotClient:
    """Sends outbound Telegram messages via Telegram Bot API."""

    def __init__(self, bot_token: str | None, timeout_seconds: float = 15.0) -> None:
        self._bot_token = bot_token
        self._timeout = timeout_seconds

    async def send(self, message: OutboundMessage) -> bool:
        if not self._bot_token:
            logger.warning("TELEGRAM_BOT_TOKEN not configured; skipping outbound send.")
            return False

        url = f"https://api.telegram.org/bot{self._bot_token}/sendMessage"
        payload = {
            "chat_id": message.recipient_id,
            "text": message.text[:4096],
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(url, json=payload)
            if response.is_success:
                return True
            logger.error(
                "Telegram API error status=%s body=%s", response.status_code, response.text[:300]
            )
            return False
