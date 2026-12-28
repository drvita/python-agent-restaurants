"""Local filesystem StoragePort adapter with strict path traversal protection."""

import re
import uuid
from pathlib import Path

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class LocalStorageAdapter:
    """Stores uploaded files inside a confined base directory."""

    def __init__(self, base_dir: Path) -> None:
        self._base_dir = base_dir.resolve()

    def _ensure_base_dir(self) -> None:
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def _sanitize_filename(self, filename: str) -> str:
        raw_name = Path(filename).name.strip()
        if not raw_name or raw_name in {".", ".."}:
            raise ValueError("Invalid filename.")
        cleaned = _SAFE_FILENAME_RE.sub("_", raw_name).strip("._")
        if not cleaned:
            raise ValueError("Invalid filename after sanitization.")
        return cleaned[:120]

    def _resolve_safe(self, storage_key: str) -> Path:
        if not storage_key or "/" in storage_key or "\\" in storage_key or ".." in storage_key:
            raise ValueError("Invalid storage key.")
        candidate = (self._base_dir / storage_key).resolve()
        try:
            candidate.relative_to(self._base_dir)
        except ValueError as exc:
            raise ValueError("Path traversal detected.") from exc
        return candidate

    def save(self, filename: str, data: bytes) -> str:
        self._ensure_base_dir()
        safe_name = self._sanitize_filename(filename)
        storage_key = f"{uuid.uuid4().hex}_{safe_name}"
        target = self._resolve_safe(storage_key)
        target.write_bytes(data)
        return storage_key

    def read(self, storage_key: str) -> bytes:
        target = self._resolve_safe(storage_key)
        if not target.exists():
            raise FileNotFoundError(f"Stored file not found: {storage_key}")
        return target.read_bytes()

    def delete(self, storage_key: str) -> bool:
        target = self._resolve_safe(storage_key)
        if not target.exists():
            return False
        target.unlink()
        return True

    def exists(self, storage_key: str) -> bool:
        target = self._resolve_safe(storage_key)
        return target.exists()
