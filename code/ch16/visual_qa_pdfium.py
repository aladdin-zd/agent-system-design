import pypdfium2 as pdfium
from pathlib import Path
from dataclasses import dataclass

@dataclass
class VisualAuditReport:
    total_pages: int
    margin_violations: list[dict]
    orphan_pages: list[int]
    blank_pages: list[int]
    passed: bool

class VisualQAVerifier:
    def __init__(self, safe_margin_pt: float = 36.0):
        self.safe_margin = safe_margin_pt

    def audit_pdf(self, pdf_path: Path) -> VisualAuditReport:
        pdf = pdfium.PdfDocument(pdf_path)
        violations = []
        orphans = []
        blanks = []

        for page_idx in range(len(pdf)):
            page = pdf[page_idx]
            width, height = page.get_size()
            textpage = page.get_textpage()
            char_count = textpage.count_chars()

            # 1. Blank page detection
            if char_count == 0 or textpage.get_text_range().strip() == "":
                blanks.append(page_idx + 1)
                continue

            # 2. Orphan page detection (< 50 chars)
            if char_count < 50:
                orphans.append(page_idx + 1)

            # 3. Margin bounding box analysis
            for char_idx in range(char_count):
                # Box: (left, bottom, right, top)
                box = textpage.get_charbox(char_idx)
                c_left, c_bottom, c_right, c_top = box

                if (c_left < self.safe_margin or
                    c_right > (width - self.safe_margin) or
                    c_bottom < self.safe_margin or
                    c_top > (height - self.safe_margin)):

                    char = textpage.get_text_range(char_idx, 1)
                    violations.append({
                        "page": page_idx + 1,
                        "char": char,
                        "box": box,
                        "reason": "Safe margin breached (< 36pt)"
                    })
                    break  # One violation per page is enough to flag

        return VisualAuditReport(
            total_pages=len(pdf),
            margin_violations=violations,
            orphan_pages=orphans,
            blank_pages=blanks,
            passed=len(violations) == 0 and len(orphans) == 0 and len(blanks) == 0
        )
