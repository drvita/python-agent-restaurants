"""Health check inbound HTTP adapter."""

from typing import Any

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from src.domain.ports.inbound.health import HealthCheckPort

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health_check(request: Request) -> JSONResponse:
    """Report service, database connectivity, and harness configuration state."""
    checker: HealthCheckPort | None = getattr(request.app.state, "health_checker", None)
    if checker is None:
        payload: dict[str, Any] = {
            "status": "error",
            "detail": "Health checker not initialized.",
        }
        return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=payload)

    result = checker.check()
    http_status = (
        status.HTTP_200_OK
        if result.get("status") == "ok"
        else status.HTTP_503_SERVICE_UNAVAILABLE
    )
    return JSONResponse(status_code=http_status, content=result)
