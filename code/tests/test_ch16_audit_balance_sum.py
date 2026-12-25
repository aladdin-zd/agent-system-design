from decimal import Decimal as D

import pytest

from conftest import load_listing


@pytest.fixture(scope="module")
def mod():
    return load_listing("ch16/audit_balance_sum.py")


def test_exact_sum_passes_where_float_would_drift(mod):
    # 0.1 + 0.2 != 0.3 in binary floats; Decimal is exact.
    assert mod.audit_balance_sum(D("0.3"), [D("0.1"), D("0.2")]) is True


def test_within_tolerance_inclusive(mod):
    assert mod.audit_balance_sum(D("10.0001"), [D("4"), D("6")]) is True  # diff == TOLERANCE
    assert mod.audit_balance_sum(D("9.9999"), [D("4"), D("6")]) is True


def test_beyond_tolerance_raises_with_details(mod):
    with pytest.raises(ValueError, match=r"Arithmetic invariant breached.*Discrepancy: 0\.0002"):
        mod.audit_balance_sum(D("10.0002"), [D("4"), D("6")])


def test_negative_discrepancy_also_raises(mod):
    with pytest.raises(ValueError):
        mod.audit_balance_sum(D("9"), [D("4"), D("6")])


def test_empty_components_means_total_must_be_zero(mod):
    assert mod.audit_balance_sum(D("0"), []) is True
    with pytest.raises(ValueError):
        mod.audit_balance_sum(D("1"), [])


def test_tolerance_constant(mod):
    assert mod.TOLERANCE == D("0.0001")
