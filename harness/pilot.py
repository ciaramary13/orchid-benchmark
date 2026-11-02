"""The pilot as an Inspect task: every task in tasks/, the 11 tools, one grader per task.

Run (from the repo root, once model credentials exist):
    inspect eval harness/pilot.py --model openrouter/<provider>/<model> --epochs 1
    inspect eval harness/pilot.py -T ids=hf-pm-0002,er-analyst-0001 --model ...
    inspect view                      # browse the traces
Dry run without a model: python -m harness.dry_run
"""

import json
import sys
from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.agent import as_solver, react
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.model import GenerateConfig
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, scorer, stderr
from inspect_ai.solver import Generate, TaskState, solver

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:  # `inspect eval harness/pilot.py` loads this file on its own
    sys.path.insert(0, str(REPO))

from harness.agent_tools import task_tools  # noqa: E402
from harness.grading import answer_format, grade  # noqa: E402

SYSTEM = """You are a research assistant at an investment firm. Today's date is {as_of}.
Answer the user's question using only the tools. They return data as stored, with units:
read the units. Nothing published after today is available, and you must not use figures
from memory. If the data can't answer the question, say so instead of guessing.

If a tool returns an error, read its message and change the call; don't send a call that
already failed again. Dates are plain YYYY-MM-DD, with no extra quote marks. If a result
says it was too long and was truncated, ask for less at a time (fewer ids, fields or dates)
rather than guessing what was cut.

{answer_format}"""

# Tool results longer than this are cut before the agent sees them. Inspect's default is
# 16 KB, which hid two thirds of the S&P 500 member list in the pilot (review/capped_runs_*.md);
# 64 KB fits every result seen there.
MAX_TOOL_OUTPUT = 64 * 1024


def load_samples(ids=None):
    samples = []
    for path in sorted((REPO / "tasks").glob("*.json")):
        t = json.loads(path.read_text(encoding="utf-8"))
        if ids and t["id"] not in ids:
            continue
        query = t["query"]
        if t.get("inputs"):
            names = ", ".join(Path(p).name for p in t["inputs"])
            query += f"\n\nAttached: {names} (open with read_input_file)."
        samples.append(Sample(id=t["id"], input=query, target=t["id"],
                              metadata={"as_of": t["as_of"], "inputs": t.get("inputs", []),
                                        "firm": t["firm"], "role": t["role"],
                                        "category": t["category"], "difficulty": t["difficulty"]}))
    return samples


@solver
def orchid_agent():
    async def solve(state: TaskState, generate: Generate) -> TaskState:
        meta = state.metadata
        # an ad-hoc query (harness/try_query.py) brings its own answer instructions
        fmt = meta.get("answer_format") or answer_format(state.sample_id)
        agent = react(
            prompt=SYSTEM.format(as_of=meta["as_of"], answer_format=fmt),
            tools=task_tools(meta["as_of"], meta.get("inputs", [])),
        )
        return await as_solver(agent)(state, generate)

    return solve


@scorer(metrics=[accuracy(), stderr()])
def orchid_grader():
    async def score(state: TaskState, target: Target) -> Score:
        result = grade(target.text, state.output.completion)
        return Score(value=CORRECT if result["passed"] else INCORRECT,
                     answer=state.output.completion[-2000:],
                     explanation=result.get("reason"), metadata=result)

    return score


@task
def orchid_pilot(ids: str | list[str] | None = None, message_limit: int = 60,
                 max_tool_output: int = MAX_TOOL_OUTPUT):
    # `inspect eval -T ids=a,b` passes a list; Python callers may pass "a,b"
    wanted = set(ids.split(",") if isinstance(ids, str) else ids) if ids else None
    return Task(dataset=MemoryDataset(load_samples(wanted), name="orchid-pilot"),
                solver=orchid_agent(), scorer=orchid_grader(), message_limit=message_limit,
                config=GenerateConfig(max_tool_output=max_tool_output))
