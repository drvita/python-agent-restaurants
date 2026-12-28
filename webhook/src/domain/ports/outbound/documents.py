"""Outbound port for extracting clean text from documents."""

from typing import Protocol


class DocumentParserPort(Protocol):
    """Extracts plain text from binary documents (e.g. PDF)."""

    def extract_text(self, data: bytes, filename: str = "") -> str: ...
