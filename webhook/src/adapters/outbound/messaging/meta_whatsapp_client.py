"""Meta WhatsApp Cloud API outbound messaging client."""

import logging

import httpx

from src.domain.entities.channel_message import OutboundMessage

logger = logging.getLogger(__name__)


class MetaWhatsAppClient:
    """Sends outbound WhatsApp messages via Meta Graph Cloud API."""

    def __init__(
        self,
        access_token: str | None,
        phone_number_id: str | None,
        api_version: str = "v21.0",
        timeout_seconds: float = 15.0,
    ) -> None:
        self._access_token = access_token
        self._phone_number_id = phone_number_id
        self._api_version = api_version
        self._timeout = timeout_seconds

    async def send(self, message: OutboundMessage) -> bool:
        if not self._access_token or not self._phone_number_id:
            logger.warning("WhatsApp Cloud API credentials not configured; skipping outbound send.")
            return False

        url = f"https://graph.facebook.com/{self._api_version}/{self._phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": message.recipient_id,
            "type": "text",
            "text": {"preview_url": False, "body": message.text[:4096]},
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.is_success:
                return True
            logger.error(
                "Meta WhatsApp API error status=%s body=%s",
                response.status_code,
                response.text[:300],
            )
            return False
