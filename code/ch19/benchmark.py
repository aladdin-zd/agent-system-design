"""Three ways to build 80 tables of 20 rows and 5 columns. No Word needed.

Run: python ch19/benchmark.py
"""
import io
import statistics
import time
import zipfile

import docx

from openxml_table_builder import format_enterprise_table

TABLES, ROWS, COLS, WIDTH = 80, 20, 5, 90.0


def with_library(fast_fill: bool) -> bytes:
    d = docx.Document()
    for _ in range(TABLES):
        t = d.add_table(ROWS, COLS)
        if fast_fill:
            for tr in t._tbl.tr_lst:
                for tc in tr.tc_lst:
                    tc.p_lst[0].add_r().text = "123.45"
        else:
            for row in t.rows:
                for cell in row.cells:
                    cell.text = "123.45"
        format_enterprise_table(t, [WIDTH] * COLS)
        d.add_paragraph()
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


def with_strings(template: bytes) -> bytes:
    """Writes the same XML as text into an empty document's package."""
    w = int(WIDTH * 20)
    cell = f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/></w:tcPr><w:p><w:r><w:t>123.45</w:t></w:r></w:p></w:tc>'
    row = "<w:tr><w:trPr><w:cantSplit/></w:trPr>" + cell * COLS + "</w:tr>"
    head = "<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>" + cell * COLS + "</w:tr>"
    grid = "<w:tblGrid>" + f'<w:gridCol w:w="{w}"/>' * COLS + "</w:tblGrid>"
    table = ('<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:jc w:val="center"/></w:tblPr>' + grid + head
             + row * (ROWS - 1) + "</w:tbl><w:p/>")
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(template)) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item)
            if item.filename == "word/document.xml":
                data = data.decode().replace("<w:sectPr", table * TABLES + "<w:sectPr", 1).encode()
            zout.writestr(item, data)
    return out.getvalue()


def median_ms(build) -> float:
    times = []
    for _ in range(5):
        start = time.perf_counter()
        data = build()
        times.append(time.perf_counter() - start)
    tables = docx.Document(io.BytesIO(data)).tables   # read it back: the package must be valid
    assert len(tables) == TABLES and tables[-1].cell(ROWS - 1, COLS - 1).text == "123.45"
    return statistics.median(times) * 1000


if __name__ == "__main__":
    empty = io.BytesIO()
    docx.Document().save(empty)
    print(f"python-docx, cell.text:            {median_ms(lambda: with_library(False)):.0f} ms")
    print(f"python-docx, cells filled as XML:  {median_ms(lambda: with_library(True)):.0f} ms")
    print(f"XML written as text:               {median_ms(lambda: with_strings(empty.getvalue())):.0f} ms")
