import zipfile

import pytest

from conftest import load_listing


@pytest.fixture(scope="module")
def san():
    return load_listing("ch20/sanitizer.py")


REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def rels(*rels_):
    return f'<?xml version="1.0"?><Relationships xmlns="{REL_NS}">{"".join(rels_)}</Relationships>'.encode()


INTERNAL = '<Relationship Id="rId1" Type="x/styles" Target="styles.xml"/>'
EXTERNAL = '<Relationship Id="rId2" Type="x/attachedTemplate" Target="file://evil/t.dotm" TargetMode="External"/>'


def settings(inner=""):
    return (f'<?xml version="1.0"?><w:settings xmlns:w="{W_NS}" '
            f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">{inner}</w:settings>').encode()


def make_docx(path, parts):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)


def read(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def test_strips_external_rels_and_template(san, tmp_path):
    src, dst = tmp_path / "in.docx", tmp_path / "out.docx"
    make_docx(src, {
        "word/_rels/settings.xml.rels": rels(INTERNAL, EXTERNAL),
        "word/settings.xml": settings('<w:zoom w:percent="100"/><w:attachedTemplate r:id="rId2"/>'),
        "word/document.xml": b"<doc/>",
    })
    v = san.sanitize_docx(src, dst)
    assert v == {"external_rels": 1, "attached_templates": 1}
    out = read(dst)
    assert b"External" not in out["word/_rels/settings.xml.rels"]
    assert b"styles.xml" in out["word/_rels/settings.xml.rels"]
    assert b"attachedTemplate" not in out["word/settings.xml"]
    assert b"w:zoom" in out["word/settings.xml"]
    assert out["word/document.xml"] == b"<doc/>"
    assert read(src)["word/settings.xml"].count(b"attachedTemplate") == 1  # source untouched


def test_clean_document_has_zero_violations_and_same_parts(san, tmp_path):
    src, dst = tmp_path / "in.docx", tmp_path / "out.docx"
    make_docx(src, {"_rels/.rels": rels(INTERNAL), "word/settings.xml": settings("<w:zoom/>"), "media/a.png": b"\x00\x01"})
    assert san.sanitize_docx(src, dst) == {"external_rels": 0, "attached_templates": 0}
    assert read(dst) == read(src)


def test_case_insensitive_part_names_and_attributes(san, tmp_path):
    src, dst = tmp_path / "in.docx", tmp_path / "out.docx"
    ext = '<Relationship Id="r" Type="t" Target="http://x" targetmode="external"/>'
    make_docx(src, {"Word/_Rels/Document.XML.RELS": rels(ext), "WORD/Settings.XML": settings("<w:attachedTemplate r:id='r'/>")})
    assert san.sanitize_docx(src, dst) == {"external_rels": 1, "attached_templates": 1}


def test_multiple_external_rels_counted(san, tmp_path):
    src, dst = tmp_path / "in.docx", tmp_path / "out.docx"
    make_docx(src, {"a.rels": rels(EXTERNAL, EXTERNAL.replace("rId2", "rId3"), INTERNAL)})
    assert san.sanitize_docx(src, dst)["external_rels"] == 2


def test_fail_closed_on_pattern_miss_non_self_closing(san, tmp_path):
    """A non-self-closing Relationship evades the regex; the XML re-check must refuse the file."""
    src, dst = tmp_path / "in.docx", tmp_path / "out.docx"
    sneaky = '<Relationship Id="r" Type="t" Target="http://x" TargetMode="External"></Relationship>'
    make_docx(src, {"word/_rels/x.rels": rels(sneaky)})
    with pytest.raises(ValueError, match="external reference left"):
        san.sanitize_docx(src, dst)


def test_fail_closed_on_non_self_closing_template(san, tmp_path):
    src, dst = tmp_path / "in.docx", tmp_path / "out.docx"
    make_docx(src, {"word/settings.xml": settings('<w:attachedTemplate r:id="r"></w:attachedTemplate>')})
    with pytest.raises(ValueError, match="word/settings.xml"):
        san.sanitize_docx(src, dst)


def test_assert_scrubbed_accepts_internal_and_rejects_external(san):
    san.assert_scrubbed("ok", rels(INTERNAL))
    with pytest.raises(ValueError):
        san.assert_scrubbed("bad", rels(EXTERNAL))
    with pytest.raises(ValueError):
        san.assert_scrubbed("bad", settings("<w:attachedTemplate/>"))


@pytest.mark.parametrize("data", [
    b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 2000,   # an encrypted .docx is an OLE container
    b"PK\x03\x04" + b"junk" * 300,
])
def test_encrypted_and_damaged_files_are_rejected(data, tmp_path):
    mod = load_listing("ch20/sanitizer.py")
    src = tmp_path / "in.docx"
    src.write_bytes(data)
    with pytest.raises(mod.RejectedDocument):
        mod.sanitize_docx(src, tmp_path / "out.docx")
    assert not (tmp_path / "out.docx").exists()


@pytest.mark.parametrize("part", ["word/vbaProject.bin", "word/embeddings/oleObject1.bin", "word/activeX/ACTIVEX1.BIN"])
def test_active_content_is_rejected(part, tmp_path):
    import zipfile
    mod = load_listing("ch20/sanitizer.py")
    src = tmp_path / "in.docx"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("word/document.xml", "<w/>")
        z.writestr(part, b"x")
    with pytest.raises(mod.RejectedDocument, match="active content"):
        mod.sanitize_docx(src, tmp_path / "out.docx")


def test_decompression_bomb_is_rejected(tmp_path, monkeypatch):
    import zipfile
    mod = load_listing("ch20/sanitizer.py")
    monkeypatch.setattr(mod, "MAX_UNPACKED", 1000)
    src = tmp_path / "in.docx"
    with zipfile.ZipFile(src, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", b"0" * 5000)
    with pytest.raises(mod.RejectedDocument, match="too large"):
        mod.sanitize_docx(src, tmp_path / "out.docx")
