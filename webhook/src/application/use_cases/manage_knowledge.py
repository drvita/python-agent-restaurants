"""Use case: manage restaurant knowledge base (PDFs and text notes)."""

from collections.abc import Callable
from datetime import UTC, datetime

from src.domain.entities.knowledge import KnowledgeDocument
from src.domain.ports.outbound.documents import DocumentParserPort
from src.domain.ports.outbound.repositories import UnitOfWorkPort
from src.domain.ports.outbound.storage import StoragePort
from src.domain.value_objects.knowledge_source_type import KnowledgeSourceType


class ManageKnowledgeUseCase:
    """Implements ManageKnowledgePort."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWorkPort],
        storage: StoragePort,
        document_parser: DocumentParserPort,
    ) -> None:
        self._uow_factory = uow_factory
        self._storage = storage
        self._document_parser = document_parser

    def list_documents(self) -> list[KnowledgeDocument]:
        with self._uow_factory() as uow:
            return uow.knowledge.list_all(only_active=False)

    def get_document(self, doc_id: int) -> KnowledgeDocument | None:
        with self._uow_factory() as uow:
            return uow.knowledge.get_by_id(doc_id)

    def create_note(self, title: str, content: str) -> KnowledgeDocument:
        clean_title = title.strip()
        clean_content = content.strip()
        if not clean_title:
            raise ValueError("Title cannot be empty.")
        if not clean_content:
            raise ValueError("Content cannot be empty.")

        doc = KnowledgeDocument(
            title=clean_title,
            source_type=KnowledgeSourceType.NOTE,
            content=clean_content,
            is_active=True,
            version=1,
        )
        with self._uow_factory() as uow:
            created = uow.knowledge.create(doc)
            uow.commit()
            return created

    def ingest_pdf(self, title: str, filename: str, data: bytes) -> KnowledgeDocument:
        if not data:
            raise ValueError("PDF payload is empty.")
        extracted = self._document_parser.extract_text(data, filename=filename)
        if not extracted.strip():
            raise ValueError("Could not extract any text from the uploaded PDF.")

        storage_key = self._storage.save(filename, data)
        clean_title = title.strip() or filename.rsplit(".", 1)[0]
        doc = KnowledgeDocument(
            title=clean_title,
            source_type=KnowledgeSourceType.PDF,
            content=extracted,
            original_filename=filename,
            storage_key=storage_key,
            is_active=True,
            version=1,
        )
        try:
            with self._uow_factory() as uow:
                created = uow.knowledge.create(doc)
                uow.commit()
                return created
        except Exception:
            self._storage.delete(storage_key)
            raise

    def update_document(
        self,
        doc_id: int,
        title: str | None = None,
        content: str | None = None,
        is_active: bool | None = None,
    ) -> KnowledgeDocument | None:
        with self._uow_factory() as uow:
            existing = uow.knowledge.get_by_id(doc_id)
            if existing is None:
                return None
            if title is not None:
                clean_title = title.strip()
                if not clean_title:
                    raise ValueError("Title cannot be empty.")
                existing.title = clean_title
            if content is not None:
                clean_content = content.strip()
                if not clean_content:
                    raise ValueError("Content cannot be empty.")
                existing.content = clean_content
            if is_active is not None:
                existing.is_active = is_active
            existing.version += 1
            existing.updated_at = datetime.now(UTC)
            updated = uow.knowledge.update(existing)
            uow.commit()
            return updated

    def delete_document(self, doc_id: int) -> bool:
        storage_key: str | None = None
        with self._uow_factory() as uow:
            existing = uow.knowledge.get_by_id(doc_id)
            if existing is None:
                return False
            storage_key = existing.storage_key
            deleted = uow.knowledge.delete(doc_id)
            uow.commit()
        if deleted and storage_key:
            self._storage.delete(storage_key)
        return deleted
