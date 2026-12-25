import shutil
from concurrent.futures import ThreadPoolExecutor

import pytest

from conftest import load_listing

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
g = load_listing("ch11/git_exec.py")
CASES = {name: (setup, command) for name, setup, command in g.CASES}


@pytest.fixture(scope="module")
def ran():
    """Every case, plain and with the flags. Each uses its own temporary repository, so they can run together."""
    jobs = [(name, flags) for name in CASES for flags in (False, True)]
    with ThreadPoolExecutor(5) as pool:
        return dict(zip(jobs, pool.map(lambda j: g.attempt(*CASES[j[0]], flags=j[1]), jobs)))


@pytest.mark.parametrize("name", list(CASES))
def test_ordinary_command_runs_the_configured_program(ran, name):
    assert ran[name, False] is True


@pytest.mark.parametrize("name", list(CASES))
def test_flags_stop_all_but_the_filter_driver(ran, name):
    assert ran[name, True] is (name == "filter.<driver>.clean")


def test_bare_repository_flag_is_enough_for_the_nested_case(monkeypatch):
    monkeypatch.setattr(g, "FLAGS", ["-c", "safe.bareRepository=explicit"])
    assert g.attempt(g.nested_bare, ["status"], flags=True) is False
