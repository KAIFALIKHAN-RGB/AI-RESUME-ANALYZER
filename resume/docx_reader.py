"""Extract text from DOCX paragraphs and tables."""
import docx

from resume.validation import validate_text


def extract_docx_text(uploaded_file):
    try:
        document = docx.Document(uploaded_file)
        parts = [para.text for para in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    parts.append(cell.text)
    except Exception as exc:
        raise ValueError("Could not read DOCX file.") from exc
    return validate_text("\n".join(parts))
