"""
resume_parser.py
------------------------------------------------------------
Extracts raw text from an uploaded resume file (PDF or DOCX).
Streamlit's file_uploader gives us an in-memory file-like object,
so both branches read directly from the buffer without touching disk.
"""

import io
import docx
import pdfplumber


def extract_resume_text(uploaded_file) -> str:
    """
    uploaded_file: a Streamlit UploadedFile (has .name and behaves
    like a file object).
    Returns: plain text content of the resume.
    """
    filename = uploaded_file.name.lower()

    if filename.endswith(".pdf"):
        return _extract_from_pdf(uploaded_file)
    elif filename.endswith(".docx"):
        return _extract_from_docx(uploaded_file)
    else:
        raise ValueError(
            f"Unsupported file type: {filename}. Please upload a PDF or DOCX resume."
        )


def _extract_from_pdf(uploaded_file) -> str:
    text_chunks = []
    uploaded_file.seek(0)
    with pdfplumber.open(uploaded_file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_chunks.append(page_text)

    text = "\n".join(text_chunks).strip()

    if not text:
        raise ValueError(
            "Could not extract text from this PDF. It may be a scanned "
            "image without a text layer — try a text-based PDF or DOCX."
        )
    return text


def _extract_from_docx(uploaded_file) -> str:
    uploaded_file.seek(0)
    file_bytes = io.BytesIO(uploaded_file.read())
    document = docx.Document(file_bytes)

    parts = [p.text for p in document.paragraphs if p.text.strip()]

    # Also pull text out of tables (common in resume templates)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    parts.append(cell.text.strip())

    text = "\n".join(parts).strip()

    if not text:
        raise ValueError("Could not extract text from this DOCX file.")
    return text
