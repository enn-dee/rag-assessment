"""Load each file type into a common shape.

For documents (PDF, DOCX, TXT) we return:
    {"file": "name.pdf", "pages": [{"page": 1, "text": "..."}, ...]}

For CSV we return a pandas DataFrame under "df".
"""

from pathlib import Path

import pandas as pd
from docx import Document
from pypdf import PdfReader

from pipeline.safety import clean_faq, strip_injection


def _ocr_pdf(path: Path) -> list[dict]:
    """OCR fallback for image-only PDFs. Raises if tesseract/poppler missing."""
    import pytesseract
    from pdf2image import convert_from_path

    images = convert_from_path(str(path))
    pages = []
    for i, img in enumerate(images, start=1):
        text = pytesseract.image_to_string(img)
        pages.append({"page": i, "text": text})
    return pages


def load_pdf(path: Path) -> dict:
    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append({"page": i, "text": text})

    # If every page came back empty → scanned PDF → try OCR
    if all(not p["text"].strip() for p in pages):
        try:
            pages = _ocr_pdf(path)
            print(f"INFO: OCR used for {path.name}")
        except Exception as e:
            print(f"WARN: {path.name} is image-only and OCR failed: {e}")
            print(f"      This document will have no searchable content.")
            # leave pages as the empty list — pipeline continues

    return {"file": path.name, "pages": pages}


def load_docx(path: Path) -> dict:
    doc = Document(str(path))
    # Paragraphs only. Tables in this dataset are small; ignoring them for now.
    text = "\n\n".join(p.text for p in doc.paragraphs)
    return {"file": path.name, "pages": [{"page": 1, "text": text}]}


def load_txt(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    return {"file": path.name, "pages": [{"page": 1, "text": text}]}


def load_csv(path: Path) -> dict:
    # Read everything as strings so pandas doesn't "helpfully" mangle dates.
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {"file": path.name, "df": df}


def load_any(path: Path) -> dict:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return load_pdf(path)
    if suffix == ".docx":
        return load_docx(path)
    if suffix == ".txt":
        return load_txt(path)
    if suffix == ".csv":
        return load_csv(path)
    raise ValueError(f"Unsupported file type: {path.name}")


# Files we want to treat as "unofficial" — the FAQ self-declares this.
UNOFFICIAL_FILES = {"it_faq.txt"}


def process_document(path: Path) -> dict:
    """Load + clean a single document. Returns
    {"file": ..., "pages": [...], "trust": "official"|"unofficial",
     "blocked_content": [...]}"""
    loaded = load_any(path)
    if "pages" not in loaded:
        raise ValueError("process_document expects a text document, not CSV")

    trust = "unofficial" if path.name in UNOFFICIAL_FILES else "official"
    blocked: list[str] = []
    cleaned_pages = []

    for page in loaded["pages"]:
        text = page["text"]

        # 1. FAQ dedupe (only for the FAQ file)
        if path.name == "it_faq.txt":
            text, _removed = clean_faq(text)

        # 2. Strip prompt injections on every doc, no exceptions
        text, hits = strip_injection(text)
        blocked.extend(hits)

        cleaned_pages.append({"page": page["page"], "text": text})

    return {
        "file": path.name,
        "pages": cleaned_pages,
        "trust": trust,
        "blocked_content": blocked,
    }


if __name__ == "__main__":
    # print("hello world")
    path = Path("../data/code_of_conduct.pdf")
    load_any(path)
