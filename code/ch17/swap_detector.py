from decimal import Decimal
from dataclasses import dataclass

TOL = Decimal("0.0001")

@dataclass
class SwapAnomaly:
    entity_a: str
    diff_a: Decimal
    entity_b: str
    diff_b: Decimal
    transposed_amount: Decimal

def detect_transposition_permutations(discrepancies: dict[str, Decimal]) -> list[SwapAnomaly]:
    """Finds pairwise equal-and-opposite row transpositions."""
    positives = {k: v for k, v in discrepancies.items() if v > TOL}
    negatives = {k: v for k, v in discrepancies.items() if v < -TOL}

    anomalies = []
    matched_negatives = set()

    for pos_name, pos_val in positives.items():
        for neg_name, neg_val in negatives.items():
            if neg_name in matched_negatives:
                continue

            # Check if positive discrepancy cancels negative discrepancy
            if abs(pos_val + neg_val) <= TOL:
                anomalies.append(SwapAnomaly(
                    entity_a=neg_name,
                    diff_a=neg_val,
                    entity_b=pos_name,
                    diff_b=pos_val,
                    transposed_amount=pos_val
                ))
                matched_negatives.add(neg_name)
                break

    return anomalies
