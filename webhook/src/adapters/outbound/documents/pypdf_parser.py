"""PyPDF-based DocumentParserPort adapter."""

import io

from pypdf import PdfReader


class PyPDFParserAdapter:
    """Extracts clean plain text from PDF bytes (or UTF-8 plain text files)."""

    def extract_text(self, data: bytes, filename: str = "") -> str:
        if not data:
            raise ValueError("Document payload is empty.")

        lower_name = filename.lower()
        is_pdf = lower_name.endswith(".pdf") or data.startswith(b"%PDF")
        if is_pdf:
            reader = PdfReader(io.BytesIO(data))
            pages: list[str] = []
            for page in reader.pages:
                text = page.extract_text() or ""
                if text.strip():
                    pages.append(text.strip())
            return "\n\n".join(pages).strip()

        return data.decode("utf-8", errors="replace").strip()
