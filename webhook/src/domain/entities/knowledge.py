"""KnowledgeDocument domain entity."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from src.domain.value_objects.knowledge_source_type import KnowledgeSourceType


@dataclass(slots=True)
class KnowledgeDocument:
    """Represents a PDF document or text note stored in the knowledge base."""

    title: str
    source_type: KnowledgeSourceType
    content: str
    original_filename: str | None = None
    storage_key: str | None = None
    is_active: bool = True
    version: int = 1
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
