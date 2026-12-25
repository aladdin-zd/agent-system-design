import sys
import unicodedata

import pytest

from conftest import load_listing


@pytest.fixture(scope="module")
def gn():
    return load_listing("ch21/glyph_normalizer.py")


def test_char_widths(gn):
    assert gn.visual_char_width("a") == 1
    assert gn.visual_char_width("ə") == 1          # schwa
    assert gn.visual_char_width("́") == 0          # combining acute (Mn)
    assert gn.visual_char_width("​") == 0          # zero width space (Cf)
    assert gn.visual_char_width("中") == 2          # CJK wide
    assert gn.visual_char_width("Ａ") == 2          # fullwidth A


def test_decomposed_and_composed_have_same_width(gn):
    composed = "Şəki"
    decomposed = unicodedata.normalize("NFD", composed)
    assert len(decomposed) > len(composed)
    assert gn.visual_string_width(composed) == gn.visual_string_width(decomposed) == 4


def test_pad_left_right_center(gn):
    assert gn.pad_monospace("ab", 5) == "ab   "
    assert gn.pad_monospace("ab", 5, "right") == "   ab"
    assert gn.pad_monospace("ab", 5, "center") == " ab  "


def test_pad_counts_combining_marks_as_zero_width(gn):
    s = "é"  # one visible cell
    assert gn.pad_monospace(s, 3) == s + "  "


def test_pad_wide_chars(gn):
    assert gn.pad_monospace("中", 4) == "中  "


def test_no_padding_when_already_wide_enough(gn):
    assert gn.pad_monospace("abcdef", 3) == "abcdef"


def test_unknown_alignment_raises(gn):
    with pytest.raises(ValueError, match="Unknown alignment"):
        gn.pad_monospace("a", 3, "justify")


def test_alignment_check_output_matches_book_comment(gn, capsys, monkeypatch):
    monkeypatch.setitem(sys.modules, "glyph_normalizer", gn)
    load_listing("ch21/alignment_check.py", name="alignment_check_listing")
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "| Şəki         |  142.50 ha |",
        "| Baki         |   89.20 ha |",
    ]
    assert len({len(l) for l in lines}) == 1  # columns line up
