import math

import pytest

torch = pytest.importorskip("torch", reason="PyTorch is not installed")

from conftest import load_listing  # noqa: E402


class FakeTokenizer:
    vocab = {"Yes": 3, "No": 5, "Maybe": 1}

    def encode(self, tok, add_special_tokens=True):
        assert add_special_tokens is False
        return [self.vocab[tok], 99]  # only the first id may be used

    def __call__(self, prompt, return_tensors=None):
        assert return_tensors == "pt"
        return _Batch(input_ids=torch.tensor([[1, 2, 3]]))


class _Batch(dict):
    def to(self, device):
        self["device"] = device
        return self


class FakeModel:
    device = "cpu"

    def __init__(self, last_logits):
        self.last = torch.tensor(last_logits, dtype=torch.float32)
        self.kwargs = None

    def __call__(self, **kw):
        self.kwargs = kw
        seq = kw["input_ids"].shape[1]
        logits = torch.zeros(1, seq, len(self.last))
        logits[0, -1, :] = self.last
        logits[0, 0, 3] = 1000.0  # earlier positions must be ignored
        return type("Out", (), {"logits": logits})()


@pytest.fixture(scope="module")
def Cls():
    return load_listing("ch30/logprob_classifier.py").LogprobClassifier


def make(Cls, logits):
    model = FakeModel(logits)
    return Cls(model, FakeTokenizer()), model


def test_token_ids_use_first_subtoken(Cls):
    clf, _ = make(Cls, [0] * 8)
    assert (clf.pos_id, clf.neg_id) == (3, 5)


def test_equal_logits_give_half(Cls):
    clf, _ = make(Cls, [0, 0, 0, 2.0, 0, 2.0, 0, 0])
    assert clf.predict_probability("p") == pytest.approx(0.5)


def test_matches_sigmoid_of_logit_difference(Cls):
    clf, model = make(Cls, [0, 0, 0, 2.0, 0, -1.0, 0, 0])
    p = clf.predict_probability("p")
    assert p == pytest.approx(1 / (1 + math.exp(-3.0)), abs=1e-6)
    assert isinstance(p, float)
    assert model.kwargs["device"] == "cpu"  # inputs were moved to model.device


def test_symmetry_and_range(Cls):
    a, _ = make(Cls, [0, 0, 0, 4.0, 0, 0.0, 0, 0])
    b, _ = make(Cls, [0, 0, 0, 0.0, 0, 4.0, 0, 0])
    pa, pb = a.predict_probability("p"), b.predict_probability("p")
    assert pa + pb == pytest.approx(1.0, abs=1e-6)
    assert 0.0 < pb < 0.5 < pa < 1.0


def test_extreme_logits_saturate_without_nan(Cls):
    hi, _ = make(Cls, [0, 0, 0, 500.0, 0, -500.0, 0, 0])
    lo, _ = make(Cls, [0, 0, 0, -500.0, 0, 500.0, 0, 0])
    assert hi.predict_probability("p") == 1.0
    assert lo.predict_probability("p") == 0.0


def test_inference_mode_is_restored_after_call(Cls):
    clf, _ = make(Cls, [0, 0, 0, 1.0, 0, 0.0, 0, 0])
    clf.predict_probability("p")
    assert not torch.is_inference_mode_enabled()  # context was restored after the call
