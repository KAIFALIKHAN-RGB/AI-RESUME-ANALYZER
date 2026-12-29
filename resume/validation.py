"""Bound uploads and extracted text before any external API request."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, BadZipFile

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_DOCX_EXPANDED_BYTES = 40 * 1024 * 1024
MAX_RESUME_CHARS = 40_000
MAX_JD_CHARS = 20_000
MAX_PDF_PAGES = 50


def validate_text(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("No readable resume text found. Use a text-based PDF or DOCX.")
    text = text.strip()
    if len(text) > MAX_RESUME_CHARS:
        raise ValueError(f"Resume text exceeds {MAX_RESUME_CHARS:,} characters.")
    return text


def validated_upload(name, data):
    suffix = Path(name).suffix.lower()
    if suffix not in {".pdf", ".docx"}:
        raise ValueError("Only PDF and DOCX resumes are supported.")
    if not data or len(data) > MAX_FILE_BYTES:
        raise ValueError("Choose a non-empty file smaller than or equal to 5 MB.")
    if suffix == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file.")
    else:
        try:
            with ZipFile(BytesIO(data)) as archive:
                members = archive.infolist()
                if (len(members) > 2000 or
                        sum(item.file_size for item in members) > MAX_DOCX_EXPANDED_BYTES):
                    raise ValueError("DOCX expands beyond the allowed size.")
                if not {"[Content_Types].xml", "word/document.xml"} <= set(archive.namelist()):
                    raise ValueError("Invalid DOCX file.")
        except BadZipFile as exc:
            raise ValueError("Invalid DOCX file.") from exc
    return suffix, BytesIO(data)
