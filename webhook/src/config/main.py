"""FastAPI application entrypoint wired via Hexagonal composition root."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.adapters.inbound.api.admin_auth import router as admin_auth_router
from src.adapters.inbound.api.admin_knowledge import router as admin_knowledge_router
from src.adapters.inbound.api.chat import router as chat_router
from src.adapters.inbound.api.health import router as health_router
from src.adapters.inbound.web.routes import router as web_router
from src.adapters.inbound.webhooks.telegram import router as telegram_webhook_router
from src.adapters.inbound.webhooks.whatsapp_cloud import router as whatsapp_webhook_router
from src.config.container import AppContainer, build_container
from src.config.settings import Settings
from src.domain.ports.outbound.llm import LLMProviderPort
from src.domain.ports.outbound.messaging import MessagingGatewayPort

logger = logging.getLogger(__name__)
_STATIC_DIR = Path(__file__).resolve().parents[2] / "static"


class _ContainerHealthChecker:
    def __init__(self, container: AppContainer) -> None:
        self._container = container

    def check(self) -> dict[str, Any]:
        return self._container.check_health()


def create_app(
    settings: Settings | None = None,
    llm_provider_override: LLMProviderPort | None = None,
    whatsapp_client_override: MessagingGatewayPort | None = None,
    telegram_client_override: MessagingGatewayPort | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        container = build_container(
            resolved_settings,
            llm_provider_override=llm_provider_override,
            whatsapp_client_override=whatsapp_client_override,
            telegram_client_override=telegram_client_override,
        )
        await container.mcp_adapter.load_into_registry(container.tool_registry)
        app.state.container = container
        app.state.health_checker = _ContainerHealthChecker(container)
        logger.info(
            "Sakura Bistro webhook service started (db=%s)", resolved_settings.database_type
        )
        try:
            yield
        finally:
            container.dispose()
            logger.info("Sakura Bistro webhook service stopped")

    app = FastAPI(
        title=resolved_settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )
    app.include_router(health_router)
    app.include_router(web_router)
    app.include_router(whatsapp_webhook_router)
    app.include_router(telegram_webhook_router)
    app.include_router(chat_router)
    app.include_router(admin_auth_router)
    app.include_router(admin_knowledge_router)
    if _STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")
    return app


app = create_app()
