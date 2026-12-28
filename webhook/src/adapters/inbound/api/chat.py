"""Public Web Chat inbound HTTP adapter (customer-only, no login required)."""

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field

from src.domain.entities.channel_message import ChannelMessage
from src.domain.value_objects.channel_type import ChannelType

router = APIRouter(prefix="/api/v1", tags=["chat"])


class ChatRequest(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    thread_id: str
    reply: str


@router.post("/chat", response_model=ChatResponse)
def web_chat(payload: ChatRequest, request: Request) -> ChatResponse:
    """Handle direct web demo chat messages without customer authentication."""
    thread_id = payload.thread_id.strip()
    message_text = payload.message.strip()
    if not thread_id or not message_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="thread_id and message cannot be blank.",
        )

    container = request.app.state.container
    incoming = ChannelMessage(
        channel=ChannelType.WEB,
        sender_id=thread_id,
        thread_id=thread_id,
        text=message_text,
    )
    outbound = container.process_message.execute(incoming)
    return ChatResponse(thread_id=outbound.thread_id, reply=outbound.text)
