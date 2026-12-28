"""Integration tests for SPEC-003: Meta WhatsApp, Telegram, Web Chat, and Admin API."""

import hashlib
import hmac
import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, BaseMessage

from src.adapters.outbound.persistence.models import Base
from src.config.main import create_app
from src.config.settings import Settings
from src.domain.entities.channel_message import OutboundMessage


class _FakeChatModel:
    def bind_tools(self, tools: list[Any]) -> "_FakeChatModel":
        return self

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        return AIMessage(content="¡Hola! Bienvenido a Sakura Bistro.")


class _FakeLLMProvider:
    @property
    def provider_name(self) -> str:
        return "fake"

    @property
    def model_name(self) -> str:
        return "fake-1"

    def get_chat_model(self) -> Any:
        return _FakeChatModel()


class _FakeMessagingClient:
    def __init__(self) -> None:
        self.sent: list[OutboundMessage] = []

    async def send(self, message: OutboundMessage) -> bool:
        self.sent.append(message)
        return True


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        database_type="sqlite",
        database_url=f"sqlite:///{(tmp_path / 'api.sqlite').as_posix()}",
        storage_dir=tmp_path / "uploads",
        menu_csv_path=Path("storage") / "menu.csv",
        whatsapp_verify_token="verify-123",
        whatsapp_app_secret="secret-wa-456",
        telegram_webhook_secret="secret-tg-789",
        admin_demo_user="admin",
        admin_demo_password="demo-password",
        admin_token_secret="token-secret-xyz",
    )


def _sign_meta(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def test_whatsapp_hub_challenge_and_hmac(tmp_path: Path) -> None:
    wa_client = _FakeMessagingClient()
    settings = _make_settings(tmp_path)
    app = create_app(
        settings,
        llm_provider_override=_FakeLLMProvider(),
        whatsapp_client_override=wa_client,
    )
    with TestClient(app) as client:
        Base.metadata.create_all(app.state.container.engine)

        bad = client.get(
            "/api/webhooks/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "wrong",
                "hub.challenge": "999",
            },
        )
        assert bad.status_code == 403

        ok = client.get(
            "/api/webhooks/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "verify-123",
                "hub.challenge": "challenge-ok",
            },
        )
        assert ok.status_code == 200
        assert ok.text == "challenge-ok"

        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {
                                        "from": "5215512345678",
                                        "type": "text",
                                        "text": {"body": "Hola"},
                                    }
                                ]
                            }
                        }
                    ]
                }
            ],
        }
        raw = json.dumps(payload).encode("utf-8")

        rejected = client.post(
            "/api/webhooks/whatsapp",
            content=raw,
            headers={"X-Hub-Signature-256": "sha256=deadbeef"},
        )
        assert rejected.status_code == 401

        accepted = client.post(
            "/api/webhooks/whatsapp",
            content=raw,
            headers={"X-Hub-Signature-256": _sign_meta(raw, "secret-wa-456")},
        )
        assert accepted.status_code == 200
        assert accepted.json()["processed"] == 1
        assert len(wa_client.sent) == 1
        assert "Sakura Bistro" in wa_client.sent[0].text


def test_telegram_webhook_secret_validation(tmp_path: Path) -> None:
    tg_client = _FakeMessagingClient()
    app = create_app(
        _make_settings(tmp_path),
        llm_provider_override=_FakeLLMProvider(),
        telegram_client_override=tg_client,
    )
    with TestClient(app) as client:
        Base.metadata.create_all(app.state.container.engine)
        payload = {"message": {"chat": {"id": 42}, "text": "Hola Telegram"}}

        denied = client.post("/api/webhooks/telegram", json=payload)
        assert denied.status_code == 401

        allowed = client.post(
            "/api/webhooks/telegram",
            json=payload,
            headers={"X-Telegram-Bot-Api-Secret-Token": "secret-tg-789"},
        )
        assert allowed.status_code == 200
        assert allowed.json()["processed"] == 1
        assert len(tg_client.sent) == 1


def test_web_chat_public_endpoint(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path), llm_provider_override=_FakeLLMProvider())
    with TestClient(app) as client:
        Base.metadata.create_all(app.state.container.engine)
        resp = client.post(
            "/api/v1/chat",
            json={"thread_id": "web-demo-1", "message": "¿Qué horario tienen?"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["thread_id"] == "web_web-demo-1"
        assert "Sakura Bistro" in data["reply"]


def test_admin_auth_and_knowledge_crud(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path), llm_provider_override=_FakeLLMProvider())
    with TestClient(app) as client:
        Base.metadata.create_all(app.state.container.engine)
        # Stub parser to avoid building complex PDF binary in unit test
        app.state.container.manage_knowledge._document_parser = type(  # type: ignore[assignment]
            "_Stub",
            (),
            {"extract_text": lambda self, data, filename="": "Texto extraído de PDF de prueba"},
        )()

        # Protected without token
        assert client.get("/api/v1/admin/knowledge").status_code == 401

        # Wrong password
        bad_login = client.post(
            "/api/v1/admin/login", json={"username": "admin", "password": "wrong"}
        )
        assert bad_login.status_code == 401

        # Valid login
        login = client.post(
            "/api/v1/admin/login", json={"username": "admin", "password": "demo-password"}
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create multiple notes
        r_notes = client.post(
            "/api/v1/admin/knowledge",
            headers=headers,
            json={
                "notes": [
                    {"title": "Horario", "content": "Mar-Dom 13:00-22:00"},
                    {"title": "Ubicación", "content": "Av. Sakura #100"},
                ]
            },
        )
        assert r_notes.status_code == 201
        note_id = r_notes.json()["created"][0]["id"]

        # Reject non-PDF upload
        bad_upload = client.post(
            "/api/v1/admin/knowledge",
            headers=headers,
            files=[("files", ("hack.exe", b"MZ...", "application/octet-stream"))],
        )
        assert bad_upload.status_code == 400

        # Upload multiple PDFs
        fake_pdf = b"%PDF-1.4\n%fake content for test\n"
        r_pdfs = client.post(
            "/api/v1/admin/knowledge",
            headers=headers,
            files=[
                ("files", ("menu_1.pdf", fake_pdf, "application/pdf")),
                ("files", ("menu_2.pdf", fake_pdf, "application/pdf")),
            ],
        )
        assert r_pdfs.status_code == 201
        assert len(r_pdfs.json()["created"]) == 2

        # List all (2 notes + 2 PDFs)
        listing = client.get("/api/v1/admin/knowledge", headers=headers)
        assert listing.status_code == 200
        assert len(listing.json()) == 4

        # Edit note
        edited = client.put(
            f"/api/v1/admin/knowledge/{note_id}",
            headers=headers,
            json={"title": "Horario Actualizado", "content": "Todos los días 12:30-22:30"},
        )
        assert edited.status_code == 200
        assert edited.json()["version"] == 2

        # Delete note
        deleted = client.delete(f"/api/v1/admin/knowledge/{note_id}", headers=headers)
        assert deleted.status_code == 200
        assert len(client.get("/api/v1/admin/knowledge", headers=headers).json()) == 3
