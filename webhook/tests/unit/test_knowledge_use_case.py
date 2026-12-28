"""Unit tests for SPEC-002: ManageKnowledgeUseCase."""

from pathlib import Path

import pytest

from src.adapters.outbound.persistence.models import Base
from src.config.container import build_container
from src.config.settings import Settings
from src.domain.value_objects.knowledge_source_type import KnowledgeSourceType


class _StubParser:
    def extract_text(self, data: bytes, filename: str = "") -> str:
        return data.decode("utf-8", errors="replace").strip()


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        database_type="sqlite",
        database_url=f"sqlite:///{(tmp_path / 'kb.sqlite').as_posix()}",
        storage_dir=tmp_path / "uploads",
        menu_csv_path=Path("storage") / "menu.csv",
    )


def test_manage_knowledge_note_lifecycle(tmp_path: Path) -> None:
    container = build_container(_make_settings(tmp_path))
    Base.metadata.create_all(container.engine)
    try:
        created = container.manage_knowledge.create_note(
            title="Política de envíos",
            content="Entrega gratis en compras mayores a $300 MXN.",
        )
        assert created.id is not None
        assert created.source_type == KnowledgeSourceType.NOTE

        listed = container.manage_knowledge.list_documents()
        assert len(listed) == 1

        updated = container.manage_knowledge.update_document(
            created.id,
            title="Envíos y entregas",
            content="Entrega gratis en compras mayores a $250 MXN.",
        )
        assert updated is not None
        assert updated.version == 2
        assert updated.title == "Envíos y entregas"

        assert container.manage_knowledge.delete_document(created.id) is True
        assert container.manage_knowledge.list_documents() == []
    finally:
        container.dispose()


def test_manage_knowledge_ingest_pdf_and_cleanup_on_delete(tmp_path: Path) -> None:
    container = build_container(_make_settings(tmp_path))
    Base.metadata.create_all(container.engine)
    container.manage_knowledge._document_parser = _StubParser()  # type: ignore[assignment]
    try:
        doc = container.manage_knowledge.ingest_pdf(
            title="Carta de Temporada",
            filename="temporada.pdf",
            data=b"Roll de temporada con mango y aguacate.",
        )
        assert doc.id is not None
        assert doc.storage_key is not None
        assert container.storage.exists(doc.storage_key) is True

        assert container.manage_knowledge.delete_document(doc.id) is True
        assert container.storage.exists(doc.storage_key) is False
    finally:
        container.dispose()


def test_manage_knowledge_rejects_empty_inputs(tmp_path: Path) -> None:
    container = build_container(_make_settings(tmp_path))
    Base.metadata.create_all(container.engine)
    try:
        with pytest.raises(ValueError, match="Title"):
            container.manage_knowledge.create_note("   ", "Contenido válido")
        with pytest.raises(ValueError, match="Content"):
            container.manage_knowledge.create_note("Título", "   ")
        with pytest.raises(ValueError, match="empty"):
            container.manage_knowledge.ingest_pdf("Vacío", "empty.pdf", b"")
    finally:
        container.dispose()
