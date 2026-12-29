from io import BytesIO
from zipfile import ZipFile

import docx
import pytest
from PyPDF2 import PdfWriter

from resume.docx_reader import extract_docx_text
from resume.pdf_reader import extract_pdf_text
from resume.validation import validated_upload, validate_text, MAX_FILE_BYTES


def test_docx_paragraph_and_table():
    doc = docx.Document()
    doc.add_paragraph("Python engineer")
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "Docker"
    stream = BytesIO()
    doc.save(stream)
    suffix, validated = validated_upload("resume.DOCX", stream.getvalue())
    assert suffix == ".docx"
    assert extract_docx_text(validated) == "Python engineer\nDocker"


@pytest.mark.parametrize("name,data", [
    ("resume.exe", b"xx"), ("resume.pdf", b"not pdf"),
    ("resume.docx", b"not zip"), ("empty.pdf", b""),
    ("big.pdf", b"%PDF-" + b"x" * MAX_FILE_BYTES),
])
def test_bad_uploads(name, data):
    with pytest.raises(ValueError):
        validated_upload(name, data)


def test_zip_not_docx():
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("plain.txt", "not a Word file")
    with pytest.raises(ValueError, match="Invalid DOCX"):
        validated_upload("fake.docx", stream.getvalue())


def test_empty_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    stream = BytesIO()
    writer.write(stream)
    _, validated = validated_upload("empty.pdf", stream.getvalue())
    with pytest.raises(ValueError, match="No readable"):
        extract_pdf_text(validated)


def test_encrypted_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.encrypt("password")
    stream = BytesIO()
    writer.write(stream)
    with pytest.raises(ValueError, match="Password"):
        extract_pdf_text(BytesIO(stream.getvalue()))


def test_text_limit():
    with pytest.raises(ValueError):
        validate_text("x" * 40001)
