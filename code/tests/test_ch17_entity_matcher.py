import pytest

from conftest import load_listing

REGISTER = ["Yeni rayonu, Örnək kəndi", "Yeni rayonu, Uydurmalı kəndi", "Yeni rayonu, Yuxarı Örnək kəndi",
            "Köhnə rayonu, Örnək kəndi", "Yeni rayonu, İkinci Örnəkkənd"]


@pytest.fixture(scope="module")
def em():
    return load_listing("ch17/entity_matcher.py")


@pytest.fixture(scope="module")
def index(em):
    return em.EntityIndex(REGISTER)


@pytest.mark.parametrize("raw, name, district, number", [
    ("Örnək kəndi (Yeni)", "ornek", "yeni", None),
    ("Yeni r., Örnək k.", "ornek", "yeni", None),
    ("Örnək k/b", "ornek", None, None),
    ("YENİ RAYONU, ÖRNƏK KƏNDİ", "ornek", "yeni", None),
    ("Birinci Örnəkkənd", "ornekkend", None, 1),
    ("Yuxarı Örnək II", "yuxari ornek", None, 2),
    ("Yeni-Kənd (k.)", "yeni kend", None, None),
])
def test_parse_entity(em, raw, name, district, number):
    assert em.parse_entity(raw) == em.Entity(name, district, number)


@pytest.mark.parametrize("raw", ["Örnək kəndi (Yeni)", "Yeni r., Örnək k.", "Yeni r., Örnək kendi", "YENİ RAYONU, ÖRNƏK KƏNDİ"])
def test_spellings_of_the_chapter_example_match(index, raw):
    assert index.find(raw) == ("match", ["Yeni rayonu, Örnək kəndi"])


def test_missing_district_goes_to_review_with_all_candidates(index):
    verdict, found = index.find("Örnək k/b")
    assert verdict == "review" and set(found) == {"Yeni rayonu, Örnək kəndi", "Köhnə rayonu, Örnək kəndi"}


def test_same_name_in_another_district_is_another_village(index):
    assert index.find("Örnək kəndi (Köhnə)") == ("match", ["Köhnə rayonu, Örnək kəndi"])
    assert index.find("Örnək kəndi (Başqa)") == ("none", [])


def test_different_ordinals_never_match(em, index):
    assert index.find("Yeni r., Birinci Örnəkkənd") == ("none", [])
    assert index.find("Yeni r., Yuxarı Örnək II") == ("none", [])
    assert em.compare(em.parse_entity("Birinci Örnəkkənd"), em.parse_entity("İkinci Örnəkkənd"))[0] == "different"


def test_typing_error_still_matches(index):
    assert index.find("Yeni r., Uydırmalı k.") == ("match", ["Yeni rayonu, Uydurmalı kəndi"])


def test_middle_band_goes_to_review(em):
    a, b = em.parse_entity("Yeni r., Örnək k."), em.parse_entity("Yeni r., Örnük k.")
    verdict, score = em.compare(a, b)
    assert verdict == "review" and 0.75 <= score < 0.88


def test_azerbaijani_letters_are_folded(em):
    forms = ["İsmayıllı", "İSMAYILLI", "ISMAYILLI", "Ismayilli", "ismayıllı"]
    assert {em.parse_entity(f).name for f in forms} == {"ismayilli"}


def test_two_equal_candidates_are_not_guessed(em):
    ix = em.EntityIndex(["Yeni r., Örnək k.", "Yeni rayonu, Örnək kəndi"])
    assert ix.find("Örnək kəndi (Yeni)")[0] == "review"


def test_empty_and_unknown(em, index):
    assert index.find("Lənkəran ş.") == ("none", [])
    assert index.find("") == ("none", [])
    assert em.EntityIndex([]).find("Örnək k.") == ("none", [])
