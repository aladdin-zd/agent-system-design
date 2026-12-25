# runtime/cowork_rt/loop/budget_manager.py
def determine_thinking_effort(task_type: str) -> str:
    """Maps task complexity to frontier model thinking effort."""
    if task_type in ("typo_fix", "format_json", "readme_update"):
        return "low"
    elif task_type in ("table_layout", "xml_compile", "refactor_single_file"):
        return "medium"
    elif task_type in ("cadastral_audit", "security_redteam", "db_migration"):
        return "max"
    return "medium"
