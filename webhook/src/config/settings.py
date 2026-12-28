"""Pydantic Settings loaded 100% from environment variables (zero hardcoded secrets)."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the Sakura Bistro omnichannel webhook service."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Service metadata
    app_name: str = "Sakura Bistro Omnichannel Agent Harness"
    app_env: str = "development"
    log_level: str = "INFO"

    # Database (sqlite default | postgres | mysql)
    database_type: str = "sqlite"
    database_url: str | None = None
    sql_echo: bool = False

    # Storage paths
    storage_dir: Path = Field(default_factory=lambda: Path("storage") / "uploads")
    menu_csv_path: Path = Field(default_factory=lambda: Path("storage") / "menu.csv")

    # LLM Provider
    llm_provider: str = "gemini"
    google_api_key: str | None = None
    google_model: str = "gemini-2.5-flash"
    google_temperature: float = 0.2

    # Channels & Webhook Security
    whatsapp_verify_token: str | None = None
    whatsapp_app_secret: str | None = None
    whatsapp_access_token: str | None = None
    whatsapp_phone_number_id: str | None = None
    whatsapp_api_version: str = "v21.0"

    telegram_bot_token: str | None = None
    telegram_webhook_secret: str | None = None

    # Admin Demo Auth (provided via environment)
    admin_demo_user: str = "admin"
    admin_demo_password: str | None = None
    admin_token_secret: str | None = None
    admin_token_ttl_seconds: int = 3600

    # Optional MCP servers JSON config
    mcp_servers_json: str | None = None

    # Upload limits
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB
