"""
pdf_service.py

Responsible for turning an uploaded PDF into clean, chunked text that's
ready to be embedded and stored in the `document_chunks` pgvector table.

Enhanced Features:
- Hybrid text extraction using PyMuPDF (fitz) and pypdf.
- Automatic OCR fallback using RapidOCR for scanned pages, image-only PDFs,
  and embedded formula/diagram snapshots.
"""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass, field

from pypdf import PdfReader
from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)

DEFAULT_CHUNK_SIZE = 500
DEFAULT_CHUNK_OVERLAP = 50  # chars of overlap between consecutive chunks

# Global OCR engine lazy loader
_ocr_engine = None


def get_ocr_engine():
    global _ocr_engine
    if _ocr_engine is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
            _ocr_engine = RapidOCR()
            logger.info("RapidOCR engine initialized successfully for PDF service.")
        except Exception as exc:
            logger.warning(f"Could not initialize RapidOCR engine: {exc}")
            _ocr_engine = False
    return _ocr_engine if _ocr_engine is not False else None


def _perform_ocr_on_image_bytes(img_bytes: bytes) -> str:
    engine = get_ocr_engine()
    if not engine:
        return ""
    try:
        results, _ = engine(img_bytes)
        if not results:
            return ""
        extracted_lines = [item[1] for item in results if item and len(item) > 1 and item[1]]
        return "\n".join(extracted_lines)
    except Exception as exc:
        logger.warning(f"OCR processing failed for page image: {exc}")
        return ""


class PDFProcessingError(Exception):
    """Raised when a PDF cannot be read at all (corrupt, encrypted, not a PDF)."""


@dataclass
class TextChunk:
    chunk_index: int
    content: str
    page_number: int | None = None
    char_count: int = field(init=False)

    def __post_init__(self) -> None:
        self.char_count = len(self.content)


@dataclass
class PDFExtractionResult:
    filename: str
    total_pages: int
    pages_with_errors: list[int]
    raw_text: str
    chunks: list[TextChunk]
    toc_text: str = ""


def _clean_text(text: str) -> str:
    """
    Light normalization: collapse excessive whitespace/newlines that PDFs
    commonly produce, without mangling paragraph structure too much.
    """
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]  # drop empty lines
    return "\n".join(lines)


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """
    Splits `text` into chunks of ~chunk_size characters, breaking on the
    nearest whitespace before the limit so words aren't split mid-token,
    then backing up by `overlap` characters for the next chunk's start.
    """
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")

    text = text.strip()
    if not text:
        return []

    chunks: list[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)

        if end < text_len:
            boundary = text.rfind(" ", start, end)
            if boundary != -1 and boundary > start:
                end = boundary

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break

        start = max(end - overlap, start + 1)

    return chunks


def process_pdf(file_bytes: bytes, filename: str) -> PDFExtractionResult:
    """
    Main entry point for the service. Converts PDF file bytes into structured chunks,
    automatically running OCR on scanned or image-heavy pages.
    """
    page_texts: list[str] = []
    failed_pages: list[int] = []
    total_pages = 0
    toc_text = ""

    # 1. Try PyMuPDF (fitz) for rich text layout + fast rendering for OCR
    try:
        import fitz
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        total_pages = len(doc)
        
        try:
            toc = doc.get_toc()
            if toc:
                toc_lines = []
                for item in toc:
                    level, title, page = item[:3]
                    indent = "  " * (level - 1)
                    toc_lines.append(f"{indent}- {title} (Page {page})")
                toc_text = "\n".join(toc_lines)
        except Exception as toc_err:
            logger.warning(f"Failed to extract Table of Contents: {toc_err}")
        
        if total_pages == 0:
            raise PDFProcessingError(f"'{filename}' contains no pages.")
            
        for i in range(total_pages):
            page_number = i + 1
            try:
                page = doc[page_idx if 'page_idx' in locals() else i]
                text = page.get_text("text") or ""
                text = text.strip()
                
                # If page contains little/no selectable text, run OCR on rendered image (restricted to short documents <= 50 pages)
                if len(text) < 30 and total_pages <= 50:
                    logger.info(f"Page {page_number} in {filename} contains insufficient text ({len(text)} chars). Running OCR...")
                    pix = page.get_pixmap(dpi=150)
                    img_bytes = pix.tobytes("png")
                    ocr_text = _perform_ocr_on_image_bytes(img_bytes)
                    if ocr_text.strip():
                        text = (text + "\n" + ocr_text).strip()
                        
                page_texts.append(text)
            except Exception as page_err:
                logger.warning(f"Error reading page {page_number} of {filename} with PyMuPDF: {page_err}")
                failed_pages.append(page_number)
                page_texts.append("")
                
        doc.close()
    except PDFProcessingError:
        raise
    except Exception as pymupdf_err:
        logger.warning(f"PyMuPDF failed to process {filename}, falling back to pypdf: {pymupdf_err}")
        # 2. Fallback to pypdf
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception as dec_err:
                    raise PDFProcessingError(f"'{filename}' is password-protected: {dec_err}") from dec_err
            
            total_pages = len(reader.pages)
            if total_pages == 0:
                raise PDFProcessingError(f"'{filename}' contains no pages.")
                
            for i, page in enumerate(reader.pages):
                page_number = i + 1
                try:
                    text = page.extract_text() or ""
                    page_texts.append(text.strip())
                except Exception as exc:
                    failed_pages.append(page_number)
                    page_texts.append("")
        except PDFProcessingError:
            raise
        except Exception as pypdf_err:
            raise PDFProcessingError(f"Failed to process '{filename}': {pypdf_err}") from pypdf_err

    full_text = _clean_text("\n".join(page_texts))

    if not full_text:
        raise PDFProcessingError(
            f"'{filename}' produced no extractable text even after OCR processing."
        )

    raw_chunks = chunk_text(full_text)
    chunks = [
        TextChunk(chunk_index=i, content=content)
        for i, content in enumerate(raw_chunks)
    ]

    return PDFExtractionResult(
        filename=filename,
        total_pages=total_pages,
        pages_with_errors=failed_pages,
        raw_text=full_text,
        chunks=chunks,
        toc_text=toc_text,
    )