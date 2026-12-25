import json
import os
from pathlib import Path

import pytest

from conftest import CODE_DIR, load_listing


@pytest.fixture(scope="module")
def ee():
    return load_listing("ch15/edit_exact.py").execute_edit_exact


def test_single_match_replaced(ee, tmp_path):
    p = tmp_path / "f.txt"
    p.write_text("alpha\nbeta\ngamma\n", encoding="utf-8", newline="\n")
    res = ee(p, "beta", "BETA!")
    assert p.read_text(encoding="utf-8") == "alpha\nBETA!\ngamma\n"
    assert res == {"status": "success", "file": str(p), "bytes_changed": 1}


def test_zero_matches_refused_and_file_untouched(ee, tmp_path):
    p = tmp_path / "f.txt"
    p.write_bytes(b"alpha\n")
    with pytest.raises(ValueError, match="not found"):
        ee(p, "zzz", "x")
    assert p.read_bytes() == b"alpha\n"


def test_multiple_matches_refused_and_file_untouched(ee, tmp_path):
    p = tmp_path / "f.txt"
    p.write_bytes(b"a a a\n")
    with pytest.raises(ValueError, match="3 times"):
        ee(p, "a", "b")
    assert p.read_bytes() == b"a a a\n"


def test_missing_file(ee, tmp_path):
    with pytest.raises(FileNotFoundError):
        ee(tmp_path / "nope.txt", "a", "b")


def test_crlf_file_keeps_crlf_with_lf_snippets(ee, tmp_path):
    p = tmp_path / "w.txt"
    p.write_bytes(b"one\r\ntwo\r\nthree\r\n")
    ee(p, "one\ntwo", "ONE\nTWO\nEXTRA")
    assert p.read_bytes() == b"ONE\r\nTWO\r\nEXTRA\r\nthree\r\n"


def test_lf_file_accepts_crlf_snippet(ee, tmp_path):
    p = tmp_path / "u.txt"
    p.write_bytes(b"one\ntwo\n")
    ee(p, "one\r\ntwo", "x\r\ny")
    assert p.read_bytes() == b"x\ny\n"


def test_utf8_and_bytes_changed(ee, tmp_path):
    p = tmp_path / "u.txt"
    p.write_text("Kəndi", encoding="utf-8")
    res = ee(p, "ə", "e")
    assert p.read_text(encoding="utf-8") == "Kendi"
    assert res["bytes_changed"] == -1


def test_no_temp_file_left_behind(ee, tmp_path):
    p = tmp_path / "f.txt"
    p.write_text("a")
    ee(p, "a", "b")
    assert [x.name for x in tmp_path.iterdir()] == ["f.txt"]


def test_book_request_fixture_applies_cleanly(ee, tmp_path):
    req = json.loads((CODE_DIR / "ch15" / "edit_exact_request.json").read_text(encoding="utf-8"))
    target = tmp_path / Path(req["path"]).name
    target.write_text("class P {\n" + req["old_str"] + "\n}\n", encoding="utf-8", newline="\n")
    ee(target, req["old_str"], req["new_str"])
    text = target.read_text(encoding="utf-8")
    assert "Invalid payment amount" in text and text.count("processPayment") == 1


def test_ambiguous_fixture_is_consistent():
    data = json.loads((CODE_DIR / "ch15" / "edit_exact_ambiguous.json").read_text(encoding="utf-8"))
    assert data["status"] == "error" and data["error_type"] == "AMBIGUOUS_TARGET"
    assert len(data["occurrences_at_lines"]) == 3 and "3 times" in data["message"]
    ok = json.loads((CODE_DIR / "ch15" / "edit_exact_success.json").read_text(encoding="utf-8"))
    assert ok["status"] == "success"


@pytest.mark.skipif(os.name != "nt", reason="NTFS streams")
def test_mark_of_the_web_survives_the_edit(ee, tmp_path):
    p = tmp_path / "downloaded.txt"
    p.write_bytes(b"alpha\n")
    with open(f"{p}:Zone.Identifier", "w") as f:
        f.write("[ZoneTransfer]\nZoneId=3\n")
    ee(p, "alpha", "beta")
    assert p.read_bytes() == b"beta\n"
    with open(f"{p}:Zone.Identifier") as f:
        assert "ZoneId=3" in f.read()
    assert [x.name for x in tmp_path.iterdir()] == ["downloaded.txt"]
