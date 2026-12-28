"""Telegram Bot API webhook inbound adapter."""

import hmac
import logging
from typing import Any

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from src.domain.entities.channel_message import ChannelMessage
from src.domain.value_objects.channel_type import ChannelType

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


@router.post("/telegram")
async def receive_telegram_webhook(request: Request) -> JSONResponse:
    """Receive Telegram Bot API updates and route them to ProcessIncomingMessagePort."""
    container = request.app.state.container
    expected_secret = container.settings.telegram_webhook_secret

    if expected_secret:
        received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not received_secret or not hmac.compare_digest(received_secret, expected_secret):
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid Telegram webhook secret token."},
            )

    try:
        payload: dict[str, Any] = await request.json()
    except ValueError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "Invalid JSON payload."},
        )

    message = payload.get("message") or payload.get("edited_message")
    if not isinstance(message, dict):
        return JSONResponse(status_code=status.HTTP_200_OK, content={"status": "ignored"})

    text_body = str(message.get("text", "")).strip()
    chat = message.get("chat") or {}
    chat_id = str(chat.get("id", "")).strip()
    if not chat_id or not text_body:
        return JSONResponse(status_code=status.HTTP_200_OK, content={"status": "ignored"})

    incoming = ChannelMessage(
        channel=ChannelType.TELEGRAM,
        sender_id=chat_id,
        thread_id=chat_id,
        text=text_body,
    )
    outbound = container.process_message.execute(incoming)
    await container.telegram_client.send(outbound)

    return JSONResponse(status_code=status.HTTP_200_OK, content={"status": "ok", "processed": 1})
