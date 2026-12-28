"""Admin knowledge base CRUD adapter (PDF uploads and text notes)."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from src.adapters.inbound.api.admin_auth import require_admin_token
from src.domain.entities.knowledge import KnowledgeDocument

router = APIRouter(prefix="/api/v1/admin/knowledge", tags=["admin-knowledge"])

_ALLOWED_PDF_TYPES = {"application/pdf", "application/octet-stream", ""}


class KnowledgeUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None, min_length=1)
    is_active: bool | None = None


def _serialize(doc: KnowledgeDocument) -> dict[str, Any]:
    return {
        "id": doc.id,
        "title": doc.title,
        "source_type": doc.source_type.value,
        "content": doc.content,
        "original_filename": doc.original_filename,
        "is_active": doc.is_active,
        "version": doc.version,
        "created_at": doc.created_at.isoformat(),
        "updated_at": doc.updated_at.isoformat(),
    }


@router.get("")
def list_knowledge(
    request: Request,
    _: str = Depends(require_admin_token),
) -> list[dict[str, Any]]:
    """List all uploaded PDF documents and text notes."""
    container = request.app.state.container
    docs = container.manage_knowledge.list_documents()
    return [_serialize(doc) for doc in docs]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_knowledge(
    request: Request,
    _: str = Depends(require_admin_token),
) -> dict[str, Any]:
    """Create one or more text notes (JSON/form) or upload one or more PDF files."""
    container = request.app.state.container
    max_bytes = container.settings.max_upload_bytes
    content_type = request.headers.get("content-type", "").lower()
    created: list[KnowledgeDocument] = []

    if "application/json" in content_type:
        body = await request.json()
        notes = body.get("notes")
        if isinstance(notes, list):
            for note in notes:
                title = str(note.get("title", "")).strip()
                content = str(note.get("content", "")).strip()
                created.append(container.manage_knowledge.create_note(title=title, content=content))
        else:
            title = str(body.get("title", "")).strip()
            content = str(body.get("content", "")).strip()
            try:
                created.append(container.manage_knowledge.create_note(title=title, content=content))
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
                ) from exc
        return {"created": [_serialize(doc) for doc in created]}

    if "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        title_override = str(form.get("title") or "").strip()
        note_content = str(form.get("content") or "").strip()

        if note_content:
            try:
                created.append(
                    container.manage_knowledge.create_note(
                        title=title_override or "Nota de restaurante",
                        content=note_content,
                    )
                )
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
                ) from exc

        uploaded_files = form.getlist("files")
        single_file = form.get("file")
        if single_file is not None and not isinstance(single_file, str):
            uploaded_files.append(single_file)

        for upload in uploaded_files:
            if isinstance(upload, str):
                continue
            filename = (upload.filename or "").strip()
            if not filename.lower().endswith(".pdf"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Only PDF files are allowed (got {filename!r}).",
                )
            if (upload.content_type or "").lower() not in _ALLOWED_PDF_TYPES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid MIME type for PDF: {upload.content_type!r}.",
                )
            data = await upload.read()
            if len(data) > max_bytes:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File {filename!r} exceeds maximum allowed size.",
                )
            if not data.startswith(b"%PDF"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File {filename!r} is not a valid PDF document.",
                )
            doc_title = title_override if (title_override and len(uploaded_files) == 1) else ""
            try:
                created.append(
                    container.manage_knowledge.ingest_pdf(
                        title=doc_title,
                        filename=filename,
                        data=data,
                    )
                )
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
                ) from exc

        if not created:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one PDF file or text note.",
            )
        return {"created": [_serialize(doc) for doc in created]}

    raise HTTPException(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail="Use application/json or multipart/form-data.",
    )


@router.put("/{doc_id}")
def update_knowledge(
    doc_id: int,
    payload: KnowledgeUpdateRequest,
    request: Request,
    _: str = Depends(require_admin_token),
) -> dict[str, Any]:
    """Update title, content, or active flag of an existing knowledge document."""
    container = request.app.state.container
    try:
        updated = container.manage_knowledge.update_document(
            doc_id=doc_id,
            title=payload.title,
            content=payload.content,
            is_active=payload.is_active,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge document not found."
        )
    return _serialize(updated)


@router.delete("/{doc_id}")
def delete_knowledge(
    doc_id: int,
    request: Request,
    _: str = Depends(require_admin_token),
) -> dict[str, Any]:
    """Delete a knowledge document and remove any associated stored PDF binary."""
    container = request.app.state.container
    deleted = container.manage_knowledge.delete_document(doc_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge document not found."
        )
    return {"deleted": True, "id": doc_id}
