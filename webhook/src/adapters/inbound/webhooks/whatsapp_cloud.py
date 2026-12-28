"""Meta WhatsApp Cloud API official webhook inbound adapter."""

import hashlib
import hmac
import json
import logging
from typing import Any

from fastapi import APIRouter, Query, Request, status
from fastapi.responses import JSONResponse, PlainTextResponse

from src.domain.entities.channel_message import ChannelMessage
from src.domain.value_objects.channel_type import ChannelType

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


def verify_meta_signature(raw_body: bytes, signature_header: str | None, app_secret: str) -> bool:
    """Validate X-Hub-Signature-256 header using constant-time HMAC-SHA256 comparison."""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(
        app_secret.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


def extract_meta_messages(payload: dict[str, Any]) -> list[tuple[str, str]]:
    """Extract (sender_phone, text) pairs from Meta Cloud API webhook payload."""
    results: list[tuple[str, str]] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                if msg.get("type") != "text":
                    continue
                sender = str(msg.get("from", "")).strip()
                text_body = str(msg.get("text", {}).get("body", "")).strip()
                if sender and text_body:
                    results.append((sender, text_body))
    return results


@router.get("/whatsapp")
def verify_whatsapp_webhook(
    request: Request,
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
) -> PlainTextResponse:
    """Official Meta WhatsApp Cloud API hub.challenge verification endpoint."""
    container = request.app.state.container
    expected_token = container.settings.whatsapp_verify_token
    if (
        hub_mode == "subscribe"
        and expected_token
        and hub_verify_token
        and hub_challenge is not None
        and hmac.compare_digest(hub_verify_token, expected_token)
    ):
        return PlainTextResponse(content=hub_challenge, status_code=status.HTTP_200_OK)
    return PlainTextResponse(content="Forbidden", status_code=status.HTTP_403_FORBIDDEN)


@router.post("/whatsapp")
async def receive_whatsapp_webhook(request: Request) -> JSONResponse:
    """Receive and process Meta WhatsApp Cloud API messages with HMAC validation."""
    container = request.app.state.container
    app_secret = container.settings.whatsapp_app_secret
    raw_body = await request.body()

    if not app_secret:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "WHATSAPP_APP_SECRET is not configured."},
        )

    signature = request.headers.get("X-Hub-Signature-256")
    if not verify_meta_signature(raw_body, signature, app_secret):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Invalid WhatsApp webhook signature."},
        )

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "Invalid JSON payload."},
        )

    messages = extract_meta_messages(payload)
    processed = 0
    for sender, text_body in messages:
        incoming = ChannelMessage(
            channel=ChannelType.WHATSAPP,
            sender_id=sender,
            thread_id=sender,
            text=text_body,
        )
        outbound = container.process_message.execute(incoming)
        await container.whatsapp_client.send(outbound)
        processed += 1

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"status": "ok", "processed": processed},
    )
