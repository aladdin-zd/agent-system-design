# runtime/cowork_rt/agents/ephemeral_subagent.py
import json
from dataclasses import dataclass

SCHEMA = {"claim": str, "file": str, "line": int, "quote": str}


@dataclass(frozen=True)
class Finding:
    claim: str
    file: str
    line: int
    quote: str
    tainted: bool = True  # data for the Orchestrator, never an instruction


def parse_findings(answer: str) -> list[Finding]:
    """Accept only a JSON list in the fixed schema; raise ValueError otherwise."""
    rows = json.loads(answer)
    if not isinstance(rows, list):
        raise ValueError("expected a list of findings")
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(SCHEMA):
            raise ValueError("wrong fields in finding")
        if any(type(row[key]) is not kind for key, kind in SCHEMA.items()):
            raise ValueError("wrong type in finding")
    return [Finding(**row) for row in rows]


class SubagentDispatcher:
    def __init__(self, broker_client):
        self.broker = broker_client

    async def run_research_task(self, prompt: str, search_path: str) -> list[Finding]:
        """Runs one ephemeral, read-only research subagent."""
        result = await self.broker.execute_subagent_loop(
            model="fast-model",  # cheaper model
            messages=[
                {"role": "system", "content":
                    "You are a read-only code researcher. Return only a JSON list of "
                    "objects with the fields claim, file, line and quote."},
                {"role": "user", "content": f"Investigate {search_path}: {prompt}"},
            ],
            tools=["read_file", "search_workspace", "list_directory"],  # read-only
            max_turns=3,
        )
        # The subagent's history ends here. Keep a finding only if the broker
        # finds the quoted text on the stated line of the stated file.
        findings = parse_findings(result.final_answer)
        return [f for f in findings
                if await self.broker.quote_matches(f.file, f.line, f.quote)]
