import unicodedata
from collections import Counter
from pathlib import Path

import pypdfium2 as pdfium


def _letters(text: str) -> Counter:
    # NFKC also splits ligatures such as "fi"; spaces and line breaks differ in a PDF
    return Counter("".join(unicodedata.normalize("NFKC", text).split()))


def audit_pdf_font_integrity(pdf_path: Path, expected_text: str | None = None):
    """Raises if a page contains U+FFFD, or if letters of the source text are missing."""
    found = Counter()
    for idx, page in enumerate(pdfium.PdfDocument(pdf_path)):
        raw_text = page.get_textpage().get_text_range()
        if "\ufffd" in raw_text:
            raise ValueError(f"Page {idx+1}: Unmapped font glyph detected (U+FFFD).")
        found += _letters(raw_text)

    # Page numbers and headers may add characters, but none may be missing
    lost = _letters(expected_text or "") - found
    if lost:
        raise ValueError(f"Letters missing from the PDF text: {dict(lost)}")
