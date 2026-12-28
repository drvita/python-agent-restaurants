"""Google Gemini adapter implementing LLMProviderPort."""

from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI


class GeminiAdapter:
    """Provides a configured ChatGoogleGenerativeAI instance behind LLMProviderPort."""

    def __init__(
        self,
        api_key: str | None,
        model: str = "gemini-2.5-flash",
        temperature: float = 0.2,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._temperature = temperature
        self._client: ChatGoogleGenerativeAI | None = None

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model

    def get_chat_model(self) -> Any:
        if not self._api_key:
            raise RuntimeError(
                "GOOGLE_API_KEY is not configured. Set it in your environment to enable Gemini."
            )
        if self._client is None:
            self._client = ChatGoogleGenerativeAI(
                model=self._model,
                temperature=self._temperature,
                google_api_key=self._api_key,
            )
        return self._client
