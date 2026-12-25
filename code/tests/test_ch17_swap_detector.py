from decimal import Decimal as D

import pytest

from conftest import load_listing


@pytest.fixture(scope="module")
def sd():
    return load_listing("ch17/swap_detector.py")


def test_equal_and_opposite_pair_found(sd):
    res = sd.detect_transposition_permutations({"A": D("5.5"), "B": D("-5.5"), "C": D("0")})
    assert res == [sd.SwapAnomaly("B", D("-5.5"), "A", D("5.5"), D("5.5"))]


def test_pair_within_tolerance(sd):
    res = sd.detect_transposition_permutations({"A": D("1.0001"), "B": D("-1.0002")})
    assert len(res) == 1  # |sum| == 0.0001 <= TOL


def test_pair_outside_tolerance_not_matched(sd):
    assert sd.detect_transposition_permutations({"A": D("1.0000"), "B": D("-1.0002")}) == []


def test_values_within_tolerance_are_ignored(sd):
    assert sd.detect_transposition_permutations({"A": D("0.0001"), "B": D("-0.0001")}) == []


def test_same_sign_never_pairs(sd):
    assert sd.detect_transposition_permutations({"A": D("2"), "B": D("2")}) == []


def test_empty_input(sd):
    assert sd.detect_transposition_permutations({}) == []


def test_each_negative_matched_only_once(sd):
    res = sd.detect_transposition_permutations({"P1": D("3"), "P2": D("3"), "N": D("-3")})
    assert len(res) == 1 and res[0].entity_a == "N" and res[0].entity_b == "P1"


def test_multiple_independent_swaps(sd):
    res = sd.detect_transposition_permutations(
        {"A": D("1"), "B": D("-1"), "C": D("7"), "D": D("-7")})
    assert {(r.entity_b, r.entity_a) for r in res} == {("A", "B"), ("C", "D")}
