"""Outbound port for LLM provider adapters."""

from typing import Any, Protocol


class LLMProviderPort(Protocol):
    """Provides a configured chat model instance without coupling domain to SDKs."""

    @property
    def provider_name(self) -> str: ...

    @property
    def model_name(self) -> str: ...

    def get_chat_model(self) -> Any: ...
