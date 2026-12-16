"""Secure PDF upload validation and PyMuPDF text extraction utilities."""

import time
import random
from pathlib import Path
from typing import Any
import pymupdf
from fastapi import UploadFile

from app.config.settings import settings
from app.utils.exceptions import ApiError

MAX_PDF_BYTES = 30 * 1024 * 1024  # 30 MB
ALLOWED_PDF_MIME_TYPES = {"application/pdf", "application/x-pdf", "application/octet-stream"}


async def validate_and_save_pdf(file: UploadFile) -> dict[str, Any]:
    """Validate uploaded PDF (extension, MIME, magic bytes, size) and save to storage."""
    if not file or not file.filename:
        raise ApiError(400, "Please select a valid PDF file to upload.")

    filename = Path(file.filename).name
    is_pdf_ext = filename.lower().endswith(".pdf")
    is_pdf_mime = not file.content_type or file.content_type.lower() in ALLOWED_PDF_MIME_TYPES

    if not is_pdf_ext or not is_pdf_mime:
        raise ApiError(400, "Only PDF documents are supported.")

    content = await file.read()
    if not content:
        raise ApiError(400, "Uploaded PDF file is empty.")

    if len(content) > MAX_PDF_BYTES:
        raise ApiError(400, "PDF file size exceeds the 30MB limit.")

    # Verify PDF header magic bytes
    if not content[:1024].lstrip().startswith(b"%PDF-"):
        raise ApiError(400, "Invalid PDF file signature. Please upload a valid PDF document.")

    upload_dir = settings.uploads_path
    upload_dir.mkdir(parents=True, exist_ok=True)
    unique_name = f"{int(time.time() * 1000)}-{random.randint(100000, 999999)}.pdf"
    target_path = upload_dir / unique_name
    target_path.write_bytes(content)

    return {
        "originalName": filename,
        "filePath": str(target_path),
        "fileSize": len(content),
        "mimeType": "application/pdf",
    }


def extract_pdf_pages_sync(file_path: str) -> dict[str, Any]:
    """Extract page-by-page text from a PDF using PyMuPDF (fitz)."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise ApiError(404, "PDF file not found on disk.")

    if path.stat().st_size == 0:
        raise ApiError(400, "Uploaded PDF file is empty.")

    try:
        pages: list[dict[str, Any]] = []
        full_parts: list[str] = []

        with pymupdf.open(str(path)) as doc:
            total_pages = len(doc)
            if total_pages == 0:
                raise ApiError(400, "PDF document contains no pages.")

            for page_index in range(total_pages):
                page = doc.load_page(page_index)
                text = (page.get_text("text") or "").strip()
                pages.append(
                    {
                        "pageNumber": page_index + 1,
                        "text": text,
                    }
                )
                if text:
                    full_parts.append(text)

            metadata = doc.metadata or {}

        full_text = "\n\n".join(full_parts).strip()
        if not full_text:
            raise ApiError(
                400,
                "Could not extract text from this PDF. It may be scanned or image-only.",
            )

        return {
            "totalPages": total_pages,
            "info": metadata,
            "pages": pages,
            "fullText": full_text,
        }
    except ApiError:
        raise
    except Exception as exc:
        raise ApiError(400, f"Failed to parse PDF document: {exc}") from exc
