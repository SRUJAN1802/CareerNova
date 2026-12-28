
import fitz
from docx import Document
from io import BytesIO
from pathlib import Path
import re


MAX_FILE_SIZE = 10 * 1024 * 1024


# ==========================================
# EXTRACT PDF TEXT
# ==========================================

def extract_pdf_text(file_bytes):

    pages = []

    with fitz.open(
        stream=file_bytes,
        filetype="pdf"
    ) as document:

        if document.needs_pass:
            raise ValueError(
                "Password-protected PDFs are not supported."
            )

        for page in document:

            page_text = page.get_text(sort=True)

            if page_text.strip():
                pages.append(page_text)

    return "\n".join(pages)


# ==========================================
# EXTRACT DOCX TEXT
# ==========================================

def extract_docx_text(file_bytes):

    document = Document(BytesIO(file_bytes))

    content = []

    # Extract paragraphs
    for paragraph in document.paragraphs:

        if paragraph.text.strip():
            content.append(paragraph.text)

    # Extract table content
    for table in document.tables:

        for row in table.rows:

            row_text = " | ".join(
                cell.text.strip()
                for cell in row.cells
            )

            if row_text.strip():
                content.append(row_text)

    return "\n".join(content)


# ==========================================
# CLEAN EXTRACTED TEXT
# ==========================================

def clean_text(text):

    text = text.replace("\r\n", "\n")

    text = re.sub(r"[ \t]+", " ", text)

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# ==========================================
# MAIN RESUME EXTRACTION FUNCTION
# ==========================================

def extract_resume_text(uploaded_file):

    if uploaded_file is None:
        raise ValueError("Please upload a resume.")

    filename = uploaded_file.name

    extension = Path(filename).suffix.lower()

    file_bytes = uploaded_file.getvalue()

    if not file_bytes:
        raise ValueError("The uploaded file is empty.")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError("File size must not exceed 10 MB.")

    if extension == ".pdf":

        text = extract_pdf_text(file_bytes)

    elif extension == ".docx":

        text = extract_docx_text(file_bytes)

    else:

        raise ValueError(
            "Unsupported file format. Use PDF or DOCX."
        )

    text = clean_text(text)

    if not text:

        raise ValueError(
            "No readable text found. "
            "Please upload a text-based resume."
        )

    return text


# ==========================================
# RESUME STATISTICS
# ==========================================

def get_resume_statistics(text):

    return {
        "word_count": len(text.split()),
        "character_count": len(text),
        "line_count": len(
            [line for line in text.splitlines()
             if line.strip()]
        )
    }
