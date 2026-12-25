# Exact Decimal invariant check: no binary floating-point drift
from decimal import Decimal

TOLERANCE = Decimal("0.0001")

def audit_balance_sum(c16_total: Decimal, c2_components: list[Decimal]) -> bool:
    computed = sum(c2_components)
    diff = abs(c16_total - computed)
    if diff > TOLERANCE:
        raise ValueError(
            f"Arithmetic invariant breached! C16: {c16_total} != C2 Sum: {computed} "
            f"(Discrepancy: {diff} ha exceeds tolerance {TOLERANCE})"
        )
    return True
