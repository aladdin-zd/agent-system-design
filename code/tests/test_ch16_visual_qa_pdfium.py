import pytest

from conftest import load_listing

pytest.importorskip("pypdfium2", reason="pypdfium2 is not installed")


def build_pdf(pages, size=(600, 800)):
    """Minimal hand-written PDF. pages: list of lists of (x, y, text); [] gives a blank page."""
    objs = {}
    n_pages = len(pages)
    page_ids = [4 + 2 * i for i in range(n_pages)]
    objs[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    kids = " ".join(f"{i} 0 R" for i in page_ids)
    objs[2] = f"<< /Type /Pages /Kids [{kids}] /Count {n_pages} >>".encode()
    objs[3] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    for i, texts in enumerate(pages):
        pid, cid = 4 + 2 * i, 5 + 2 * i
        ops = "".join(f"BT /F1 12 Tf {x} {y} Td ({t}) Tj ET\n" for x, y, t in texts).encode()
        objs[pid] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {size[0]} {size[1]}] "
                     f"/Contents {cid} 0 R /Resources << /Font << /F1 3 0 R >> >> >>").encode()
        objs[cid] = b"<< /Length %d >>\nstream\n" % len(ops) + ops + b"endstream"
    out = bytearray(b"%PDF-1.4\n")
    offsets = {}
    for num in sorted(objs):
        offsets[num] = len(out)
        out += b"%d 0 obj\n" % num + objs[num] + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for num in sorted(objs):
        out += b"%010d 00000 n \n" % offsets[num]
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


@pytest.fixture(scope="module")
def mod():
    return load_listing("ch16/visual_qa_pdfium.py")


LONG = "This is a body line that is comfortably longer than fifty characters in total."


def test_clean_page_passes(mod, tmp_path):
    p = tmp_path / "ok.pdf"
    p.write_bytes(build_pdf([[(100, 400, LONG)]]))
    rep = mod.VisualQAVerifier().audit_pdf(p)
    assert rep.total_pages == 1
    assert rep.passed is True
    assert rep.margin_violations == rep.orphan_pages == rep.blank_pages == []


def test_margin_violation_flagged_once_per_page(mod, tmp_path):
    p = tmp_path / "margin.pdf"
    p.write_bytes(build_pdf([[(10, 400, LONG)]]))  # starts inside the 36pt margin
    rep = mod.VisualQAVerifier().audit_pdf(p)
    assert rep.passed is False
    assert len(rep.margin_violations) == 1
    v = rep.margin_violations[0]
    assert v["page"] == 1 and v["char"] == "T" and v["box"][0] < 36


def test_custom_margin_changes_outcome(mod, tmp_path):
    p = tmp_path / "m.pdf"
    p.write_bytes(build_pdf([[(10, 400, LONG)]]))
    assert mod.VisualQAVerifier(safe_margin_pt=5).audit_pdf(p).passed is True


def test_blank_and_orphan_pages(mod, tmp_path):
    p = tmp_path / "multi.pdf"
    p.write_bytes(build_pdf([[(100, 400, LONG)], [], [(100, 400, "short")]]))
    rep = mod.VisualQAVerifier().audit_pdf(p)
    assert rep.total_pages == 3
    assert rep.blank_pages == [2]
    assert rep.orphan_pages == [3]
    assert rep.passed is False


def test_report_is_a_dataclass(mod):
    r = mod.VisualAuditReport(1, [], [], [], True)
    assert r.passed and r.total_pages == 1
