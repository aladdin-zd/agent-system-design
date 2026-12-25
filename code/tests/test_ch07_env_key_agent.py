from conftest import load_listing


def test_counterexample_secret_stays_in_heap_attribute(monkeypatch):
    """The listing shows the anti-pattern: the key is a plain attribute for the whole session."""
    monkeypatch.setenv("API_KEY", "dummy-test-value-not-a-secret")
    mod = load_listing("ch07/env_key_agent.py")
    session = mod.AgentSession()
    assert session.api_key == "dummy-test-value-not-a-secret"
    # Anyone holding the object (a debugger, vars() dump) can read it in plain text.
    assert "dummy-test-value-not-a-secret" in vars(session).values()
    # Even after the environment is cleaned, the copy lives on in the object.
    monkeypatch.delenv("API_KEY")
    assert session.api_key == "dummy-test-value-not-a-secret"


def test_missing_env_gives_none(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    mod = load_listing("ch07/env_key_agent.py")
    assert mod.AgentSession().api_key is None
