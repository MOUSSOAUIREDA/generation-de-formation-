from io import BytesIO
from pathlib import Path
import re

from docx import Document as DocxDocument
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024  # 20 MB


def get_file_extension(filename: str) -> str:
    return Path(filename or "").suffix.lower()


def validate_document_file(filename: str, file_bytes: bytes) -> str:
    ext = get_file_extension(filename)
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Format non supporté. Formats acceptés : PDF (.pdf), Word (.docx), Texte (.txt)."
        )

    if not file_bytes:
        raise ValueError("Le fichier est vide.")

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise ValueError("Le fichier dépasse la taille maximale autorisée (20 Mo).")

    return ext.lstrip(".")


def _normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(BytesIO(file_bytes))
    pages: list[str] = []

    for page_index, page in enumerate(reader.pages, start=1):
        try:
            page_text = page.extract_text() or ""
        except Exception:
            page_text = ""

        cleaned = page_text.strip()
        if cleaned:
            pages.append(f"[Page {page_index}]\n{cleaned}")

    return _normalize_text("\n\n".join(pages))


def extract_text_from_docx(file_bytes: bytes) -> str:
    doc = DocxDocument(BytesIO(file_bytes))
    parts: list[str] = []

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            row_line = " | ".join(c for c in cells if c)
            if row_line:
                parts.append(row_line)

    return _normalize_text("\n\n".join(parts))


def extract_text_from_txt(file_bytes: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            decoded = file_bytes.decode(encoding)
            return _normalize_text(decoded)
        except UnicodeDecodeError:
            continue

    return _normalize_text(file_bytes.decode("utf-8", errors="ignore"))


def extract_text(file_bytes: bytes, file_type: str) -> str:
    normalized_type = file_type.lower().lstrip(".")

    if normalized_type == "pdf":
        text = extract_text_from_pdf(file_bytes)
    elif normalized_type == "docx":
        text = extract_text_from_docx(file_bytes)
    elif normalized_type == "txt":
        text = extract_text_from_txt(file_bytes)
    else:
        raise ValueError(f"Type de fichier non supporté : {file_type}")

    if not text or len(text) < 20:
        raise ValueError(
            "Impossible d'extraire suffisamment de texte de ce fichier. "
            "S'il s'agit d'un PDF scanné (image), utilisez un PDF avec texte sélectionnable."
        )

    return text


def chunk_text(
    text: str,
    chunk_size: int = 1200,
    overlap: int = 200,
) -> list[str]:
    cleaned = _normalize_text(text)
    if not cleaned:
        return []

    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    text_length = len(cleaned)

    while start < text_length:
        end = min(start + chunk_size, text_length)

        if end < text_length:
            # Prefer splitting on a paragraph or sentence boundary
            boundary = cleaned.rfind("\n\n", start + chunk_size // 2, end)
            if boundary == -1:
                boundary = cleaned.rfind(". ", start + chunk_size // 2, end)
                if boundary != -1:
                    boundary += 1
            if boundary == -1:
                boundary = cleaned.rfind("\n", start + chunk_size // 2, end)
            if boundary == -1:
                boundary = cleaned.rfind(" ", start + chunk_size // 2, end)
            if boundary != -1 and boundary > start:
                end = boundary

        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = max(end - overlap, start + 1)
        start = next_start

    return chunks
