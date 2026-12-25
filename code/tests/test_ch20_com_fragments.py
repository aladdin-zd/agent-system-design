"""ch20 COM fragments run against a recording fake `word`; no Word/COM is ever started."""
from conftest import listing_source


class Recorder:
    """Records attribute sets and method calls."""

    def __init__(self, name="word"):
        object.__setattr__(self, "_name", name)
        object.__setattr__(self, "log", [])

    def __setattr__(self, k, v):
        self.log.append(("set", self._name + "." + k, v))
        object.__setattr__(self, k, v)

    def __getattr__(self, k):
        child = Recorder(self._name + "." + k)
        object.__setattr__(child, "log", self.log)
        object.__setattr__(self, k, child)
        return child

    def __call__(self, *a, **kw):
        self.log.append(("call", self._name, a, kw))


def run(rel, word):
    exec(compile(listing_source(rel), rel, "exec"), {"word": word, "src": "C:/tmp/copy.docx"})


def test_counterexample_flawed_options_leave_attached_template_untouched():
    """The listing is labelled FLAWED: it only flips Word UI/option flags; nothing in it
    neutralises w:attachedTemplate or external relationships, so a hostile document still carries them."""
    word = Recorder()
    run("ch20/flawed_com_options.py", word)
    sets = {k: v for kind, k, v in word.log if kind == "set"}
    assert sets["word.Visible"] is False
    assert sets["word.DisplayAlerts"] == 0
    assert sets["word.AutomationSecurity"] == 3
    assert sets["word.Options.UpdateLinksAtOpen"] is False
    # Nothing at all concerns templates, relationships or documents:
    assert not [k for k in sets if "emplate" in k or "Rels" in k or "Documents" in k]
    assert not [e for e in word.log if e[0] == "call"]
    # And the book's own comment on the line states the gap:
    assert "does not stop attachedTemplate" in listing_source("ch20/flawed_com_options.py")


def test_open_with_dummy_password_passes_wrong_password_and_read_only():
    word = Recorder()
    run("ch20/open_with_dummy_password.py", word)
    (call,) = [e for e in word.log if e[0] == "call"]
    assert call[1] == "word.Documents.Open"
    assert call[2] == ("C:/tmp/copy.docx",)
    kw = call[3]
    assert kw["ReadOnly"] is True and kw["NoEncodingDialog"] is True
    assert kw["PasswordDocument"] == kw["WritePasswordDocument"] == "coworker-wrong-pwd"
