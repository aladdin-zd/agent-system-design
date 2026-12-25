import pytest

docx = pytest.importorskip("docx", reason="python-docx is not installed")

from docx.oxml.ns import qn  # noqa: E402

from conftest import load_listing  # noqa: E402


@pytest.fixture(scope="module")
def fmt():
    return load_listing("ch19/openxml_table_builder.py").format_enterprise_table


def make_table(rows=3, cols=2):
    d = docx.Document()
    return d, d.add_table(rows=rows, cols=cols)


def test_table_centered(fmt):
    _, t = make_table()
    fmt(t, [100, 50])
    jcs = t._tbl.tblPr.findall(qn("w:jc"))
    assert len(jcs) == 1 and jcs[0].get(qn("w:val")) == "center"


def test_header_row_repeats_and_cant_split(fmt):
    _, t = make_table()
    fmt(t, [100, 50])
    hdr = t.rows[0]._tr.trPr
    assert hdr.find(qn("w:tblHeader")) is not None
    assert hdr.find(qn("w:cantSplit")) is not None
    for row in t.rows[1:]:
        trPr = row._tr.trPr
        assert trPr.find(qn("w:cantSplit")) is not None
        assert trPr.find(qn("w:tblHeader")) is None


def test_widths_in_dxa(fmt):
    _, t = make_table()
    fmt(t, [100, 72.5])
    for row in t.rows:
        w = [c._tc.tcPr.find(qn("w:tcW")) for c in row.cells]
        assert [(x.get(qn("w:w")), x.get(qn("w:type"))) for x in w] == [("2000", "dxa"), ("1450", "dxa")]


def test_no_duplicate_tcW_when_run_twice_on_widths(fmt):
    _, t = make_table()
    fmt(t, [10, 10])
    fmt(t, [20, 20])
    for row in t.rows:
        for c in row.cells:
            tcws = c._tc.tcPr.findall(qn("w:tcW"))
            assert len(tcws) == 1 and tcws[0].get(qn("w:w")) == "400"
    assert len(t._tbl.tblPr.findall(qn("w:jc"))) == 1


def test_too_few_widths_ok_extra_widths_fail(fmt):
    _, t = make_table(rows=2, cols=2)
    fmt(t, [100])  # only the first column gets a width
    assert t.rows[0].cells[0]._tc.tcPr.find(qn("w:tcW")).get(qn("w:w")) == "2000"
    with pytest.raises(ValueError):
        fmt(t, [1, 2, 3])


def test_survives_save_and_reload(fmt, tmp_path):
    d, t = make_table()
    fmt(t, [100, 50])
    p = tmp_path / "t.docx"
    d.save(p)
    t2 = docx.Document(p).tables[0]
    assert t2.rows[0]._tr.trPr.find(qn("w:tblHeader")) is not None
