import pytest

from conftest import load_listing

m = load_listing("ch09/stream_detokenizer.py")
VAULT = {"VAULT_PERSON_001": "Ali Nümunəli", "VAULT_ID_001": "AZE0000000"}


def run(chunks):
    d = m.StreamDetokenizer(VAULT)
    shown = [d.feed(c) for c in chunks]
    return shown, "".join(shown) + d.close()


def test_the_example_of_the_chapter():
    shown, full = run(["Update VAULT_PER", "SON_001 now"])
    assert shown[0] == "Update " and full == "Update Ali Nümunəli now"


def test_every_way_to_cut_a_sentence_in_three():
    s = "Update VAULT_PERSON_001 (VAULT_ID_001) in VALUE V"
    for i in range(len(s) + 1):
        for j in range(i, len(s) + 1):
            shown, full = run([s[:i], s[i:j], s[j:]])
            assert full == "Update Ali Nümunəli (AZE0000000) in VALUE V"
            assert "VAULT_" not in "".join(shown)


def test_one_character_at_a_time():
    assert run(list("VAULT_ID_001VAULT_PERSON_001."))[1] == "AZE0000000Ali Nümunəli."


@pytest.mark.parametrize("chunks", [
    ["VAULT_PERSON_999"], ["vault_person_001 x"], ["VAULT_PERSON 001"], ["a VAULT_PER"],
    ["VAULT_\nPERSON_001"], ["VAULT_ID_0012"], ["VAULT_ID_001", "2 is another person"],
])
def test_an_altered_token_fails_loudly(chunks):
    with pytest.raises(m.UnknownToken):
        run(chunks)


def test_ordinary_text_at_the_end_is_released():
    assert run(["ends with V"])[1] == "ends with V"
