"""Use case: process a normalized incoming message from any channel."""

from src.application.harness.runner import AgentHarnessRunner
from src.domain.entities.channel_message import ChannelMessage, OutboundMessage


def normalize_thread_id(channel: str, thread_id: str) -> str:
    """Prefix thread_id with the channel name to isolate conversations per channel."""
    clean = thread_id.strip()
    prefix = f"{channel}_"
    return clean if clean.startswith(prefix) else f"{prefix}{clean}"


class ProcessIncomingMessageUseCase:
    """Implements ProcessIncomingMessagePort."""

    def __init__(self, runner: AgentHarnessRunner) -> None:
        self._runner = runner

    def execute(self, message: ChannelMessage) -> OutboundMessage:
        scoped_thread_id = normalize_thread_id(message.channel.value, message.thread_id)
        reply_text = self._runner.invoke(
            thread_id=scoped_thread_id,
            user_text=message.text,
            channel=message.channel,
        )
        return OutboundMessage(
            channel=message.channel,
            recipient_id=message.sender_id,
            thread_id=scoped_thread_id,
            text=reply_text,
            metadata=dict(message.metadata),
        )
