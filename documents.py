from io import BytesIO
from pathlib import Path

from pypdf import PdfReader


def read_pdf(name, data):
    title = Path(name).name
    page = {"title": title, "url": "", "dates": {}, "ids": set(), "addresses": set(),
            "links": set(), "text": "", "error": "", "pdf_pages": []}
    if len(data) > 10_000_000:
        raise ValueError("Each PDF must be smaller than 10 MB.")
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            page["error"] = "Encrypted PDF"
        elif len(reader.pages) > 100:
            page["error"] = "PDF exceeds 100 pages"
        else:
            pages = page["pdf_pages"]
            for part in reader.pages:
                pages.append((part.extract_text() or "").strip())
            if not any(pages):
                page["error"] = "No selectable text. This PDF may need OCR."
            page["blank"] = [i for i, content in enumerate(pages, 1) if not content]
            page["text"] = "\n".join(pages)
    except Exception:
        page["error"] = "Unable to extract PDF text"
    return page
