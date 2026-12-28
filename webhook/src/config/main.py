"""FastAPI application entrypoint wired via Hexagonal composition root."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from src.adapters.inbound.api.health import router as health_router
from src.config.container import AppContainer, build_container
from src.config.settings import Settings

logger = logging.getLogger(__name__)


class _ContainerHealthChecker:
    def __init__(self, container: AppContainer) -> None:
        self._container = container

    def check(self) -> dict[str, Any]:
        return self._container.check_health()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        container = build_container(resolved_settings)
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
    return app


app = create_app()
