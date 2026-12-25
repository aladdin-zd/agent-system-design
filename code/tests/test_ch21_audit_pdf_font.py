import sys
import types

import pytest

from conftest import load_listing


class FakeTextPage:
    def __init__(self, text):
        self.text = text

    def get_text_range(self):
        return self.text


class FakePage:
    def __init__(self, text):
        self.text = text

    def get_textpage(self):
        return FakeTextPage(self.text)


@pytest.fixture
def audit(monkeypatch):
    fake = types.ModuleType("pypdfium2")
    fake.pages = []
    fake.opened = []

    def PdfDocument(path):
        fake.opened.append(path)
        return [FakePage(t) for t in fake.pages]

    fake.PdfDocument = PdfDocument
    monkeypatch.setitem(sys.modules, "pypdfium2", fake)  # pure-logic test: no pdfium needed
    return load_listing("ch21/audit_pdf_font.py").audit_pdf_font_integrity, fake


def test_clean_pdf_returns_none(audit):
    fn, fake = audit
    fake.pages = ["Hello", "Əə text"]
    assert fn("x.pdf") is None
    assert fake.opened == ["x.pdf"]


def test_replacement_glyph_reports_page_number(audit):
    fn, fake = audit
    fake.pages = ["ok", "ok too", "bad � glyph"]
    with pytest.raises(ValueError, match=r"Page 3: Unmapped font glyph"):
        fn("x.pdf")


def test_first_bad_page_wins(audit):
    fn, fake = audit
    fake.pages = ["�", "�"]
    with pytest.raises(ValueError, match="Page 1"):
        fn("x.pdf")


def test_empty_document(audit):
    fn, fake = audit
    fake.pages = []
    assert fn("x.pdf") is None


def test_letter_replaced_by_the_font_is_found_by_comparison(audit):
    fn, fake = audit
    fake.pages = ["S·hif· 14"]  # what a built-in Courier without ə leaves in the text layer
    assert fn("x.pdf") is None  # the replacement-character check alone sees nothing
    with pytest.raises(ValueError, match="'ə': 2"):
        fn("x.pdf", "Səhifə 14")


def test_extra_header_and_ligature_are_not_a_finding(audit):
    fn, fake = audit
    fake.pages = ["Page 1\nﬁnal ə\nreport"]
    assert fn("x.pdf", "final ə report") is None


def test_real_pdf_with_builtin_courier(tmp_path):
    fitz = pytest.importorskip("fitz")
    pytest.importorskip("pypdfium2")
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Səhifə 14", fontname="cour")
    doc.save(tmp_path / "x.pdf")
    fn = load_listing("ch21/audit_pdf_font.py").audit_pdf_font_integrity
    with pytest.raises(ValueError, match="missing"):
        fn(tmp_path / "x.pdf", "Səhifə 14")
