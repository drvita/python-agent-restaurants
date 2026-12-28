"""Knowledge source types supported in the admin knowledge base."""

from enum import StrEnum


class KnowledgeSourceType(StrEnum):
    """Origin format of a knowledge document."""

    PDF = "pdf"
    NOTE = "note"
