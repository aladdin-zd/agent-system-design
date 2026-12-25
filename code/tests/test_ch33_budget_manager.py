import pytest

from conftest import load_listing


@pytest.fixture(scope="module")
def effort():
    return load_listing("ch33/budget_manager.py").determine_thinking_effort


@pytest.mark.parametrize("task, expected", [
    ("typo_fix", "low"), ("format_json", "low"), ("readme_update", "low"),
    ("table_layout", "medium"), ("xml_compile", "medium"), ("refactor_single_file", "medium"),
    ("cadastral_audit", "max"), ("security_redteam", "max"), ("db_migration", "max"),
])
def test_known_task_types(effort, task, expected):
    assert effort(task) == expected


@pytest.mark.parametrize("task", ["unknown", "", "TYPO_FIX", "typo_fix "])
def test_unknown_defaults_to_medium_and_matching_is_exact(effort, task):
    assert effort(task) == "medium"
