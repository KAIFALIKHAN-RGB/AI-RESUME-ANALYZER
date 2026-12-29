"""Extract text from a bounded, text-based PDF."""
from PyPDF2 import PdfReader

from resume.validation import MAX_PDF_PAGES, validate_text


def extract_pdf_text(uploaded_file):
    try:
        reader = PdfReader(uploaded_file)
        if reader.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ValueError(f"PDF must have at most {MAX_PDF_PAGES} pages.")
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Could not read PDF file.") from exc
    return validate_text(text)
