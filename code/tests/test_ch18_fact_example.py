import json

from conftest import CODE_DIR


def test_fact_example_is_a_statement_with_provenance():
    data = json.loads((CODE_DIR / "ch18" / "fact_example.json").read_text(encoding="utf-8"))
    assert set(data) == {"category", "key", "value", "provenance"}
    # Chapter 12 refuses facts phrased as instructions
    assert not any(w in " ".join(data.values()).lower() for w in ("must", "always", "never"))
    assert all(isinstance(v, str) and v for v in data.values())
