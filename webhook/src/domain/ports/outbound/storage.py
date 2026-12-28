"""Outbound port for binary file storage."""

from typing import Protocol


class StoragePort(Protocol):
    """Saves, reads, and deletes uploaded binary artifacts."""

    def save(self, filename: str, data: bytes) -> str: ...

    def read(self, storage_key: str) -> bytes: ...

    def delete(self, storage_key: str) -> bool: ...

    def exists(self, storage_key: str) -> bool: ...
