"""Inbound port for managing the restaurant knowledge base."""

from typing import Protocol

from src.domain.entities.knowledge import KnowledgeDocument


class ManageKnowledgePort(Protocol):
    """CRUD and ingestion operations for PDF documents and text notes."""

    def list_documents(self) -> list[KnowledgeDocument]: ...

    def get_document(self, doc_id: int) -> KnowledgeDocument | None: ...

    def create_note(self, title: str, content: str) -> KnowledgeDocument: ...

    def ingest_pdf(self, title: str, filename: str, data: bytes) -> KnowledgeDocument: ...

    def update_document(
        self,
        doc_id: int,
        title: str | None = None,
        content: str | None = None,
        is_active: bool | None = None,
    ) -> KnowledgeDocument | None: ...

    def delete_document(self, doc_id: int) -> bool: ...
