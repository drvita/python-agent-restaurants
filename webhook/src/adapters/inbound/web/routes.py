"""Routes serving the mobile-first Web Chat (/) and Admin Knowledge Panel (/admin)."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, JSONResponse

router = APIRouter(tags=["web"])

_STATIC_DIR = Path(__file__).resolve().parents[4] / "static"


@router.get("/", include_in_schema=False)
def landing_and_chat() -> FileResponse:
    """Serve the Sakura Bistro landing page and WhatsApp-style chat emulator."""
    return FileResponse(_STATIC_DIR / "index.html")


@router.get("/admin", include_in_schema=False)
def admin_panel() -> FileResponse:
    """Serve the demo administrator knowledge base panel."""
    return FileResponse(_STATIC_DIR / "admin.html")


@router.get("/api/v1/admin/demo-hint")
def admin_demo_hint(request: Request) -> JSONResponse:
    """Expose copyable demo credentials only outside production."""
    settings = request.app.state.container.settings
    if settings.app_env.lower() == "production" or not settings.admin_demo_password:
        return JSONResponse(content={"enabled": False})
    return JSONResponse(
        content={
            "enabled": True,
            "username": settings.admin_demo_user,
            "password": settings.admin_demo_password,
        }
    )
