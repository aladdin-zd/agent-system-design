from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.table import Table


def format_enterprise_table(table: Table, col_widths_pt: list[float]):
    """Applies low-level OpenXML properties for predictable print layout."""
    if len(col_widths_pt) > len(table.columns):
        raise ValueError("more widths than columns")

    # 1. Center alignment
    tblPr = table._tbl.tblPr
    jc = tblPr.get_or_add_jc()  # placed in schema order, no duplicate
    jc.set(qn('w:val'), 'center')

    # 2. Configure Header Row
    header_tr = table.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement('w:tblHeader')
    header_tr.append(tblHeader)
    cantSplit_header = OxmlElement('w:cantSplit')
    header_tr.append(cantSplit_header)

    # 3. Configure all data rows with cantSplit
    for row in table.rows[1:]:
        trPr = row._tr.get_or_add_trPr()
        cantSplit = OxmlElement('w:cantSplit')
        trPr.append(cantSplit)

    # 4. Set exact column widths in DXA (1 pt = 20 dxa). Walk the XML directly: row.cells
    #    rebuilds the whole table grid on every call, which is slow on long tables
    for tr in table._tbl.tr_lst:
        for tc, width_pt in zip(tr.tc_lst, col_widths_pt):
            tcW = tc.get_or_add_tcPr().get_or_add_tcW()  # reuse the cell's existing w:tcW
            tcW.set(qn('w:w'), str(int(width_pt * 20)))
            tcW.set(qn('w:type'), 'dxa')
