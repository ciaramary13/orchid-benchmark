"""Run the agent on one query and print every tool call and result (J1: manual test entry point).

Uses the pilot's own agent, tools, as-of cap and system prompt; nothing is graded unless --task
is given. From the repo root:

    python -m harness.try_query --as-of 2023-01-03 "What was EUR/USD on 30 Dec 2022?"
    python -m harness.try_query --task hf-pm-0002            # a pilot task, graded
    python -m harness.try_query --model openrouter/z-ai/glm-5.3 --task hf-quant-0004 --limit 60

Model keys come from .env (OPENROUTER_API_KEY, or ORCHID_API_KEY + ORCHID_BASE_URL).
Logs go to logs/manual/.
"""

import argparse
import os
from pathlib import Path

from inspect_ai import Task
from inspect_ai import eval as inspect_eval
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.model import GenerateConfig

from harness.grading import grade
from harness.pilot import MAX_TOOL_OUTPUT, load_samples, orchid_agent
from harness.trace_stats import print_run

REPO = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = "openrouter/anthropic/claude-sonnet-5.5"

FREE_FORMAT = ("When you are done, call submit() with your answer: the figures with their units, "
               "and which tool results they came from. If the data can't answer the question, say so.")


def load_env(path=REPO / ".env"):
    """Put KEY=value lines from .env into the environment (existing variables win)."""
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def build_sample(query, as_of, task_id):
    if task_id:
        sample = load_samples({task_id})[0]
        if as_of:
            sample.metadata["as_of"] = as_of
        return sample
    return Sample(id="manual", input=query, target="manual",
                  metadata={"as_of": as_of, "inputs": [], "answer_format": FREE_FORMAT})


def model_args(model):
    """OpenAI rejects "strict" tool schemas that have optional arguments, and Inspect sends tools
    as strict by default on OpenAI-compatible APIs. Turn it off for every model, so all models
    see the same tool definitions (the full runs pass `-M strict_tools=false` for the same reason)."""
    return {"strict_tools": False} if model.startswith(("openrouter/", "openai-api/")) else {}


def run(query=None, as_of=None, task_id=None, model=DEFAULT_MODEL, limit=30, quiet=False):
    """Run one query; return the finished Inspect sample."""
    load_env()
    sample = build_sample(query, as_of, task_id)
    task = Task(dataset=MemoryDataset([sample]), solver=orchid_agent(), message_limit=limit,
                config=GenerateConfig(max_tool_output=MAX_TOOL_OUTPUT))
    log = inspect_eval(task, model=model, model_args=model_args(model),
                       log_dir=str(REPO / "logs" / "manual"), display="none")[0]
    if log.status != "success" or not log.samples:
        raise RuntimeError(f"run failed: {log.error.message if log.error else log.status}")
    result = log.samples[0]
    if not quiet:
        print(f"MODEL {model} | AS-OF {result.metadata['as_of']}\nQUERY {result.input}")
        print_run(result)
        print("\nANSWER\n" + result.output.completion.strip())
        if task_id:
            g = grade(task_id, result.output.completion)
            print(f"\nGRADE {'pass' if g['passed'] else 'fail'}: {g.get('reason')}")
        print(f"\nlog: {log.location}")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("query", nargs="?", help="the question (omit with --task)")
    p.add_argument("--as-of", help="today's date for the agent, YYYY-MM-DD (required without --task)")
    p.add_argument("--task", help="run a pilot task by id instead of a free query")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--limit", type=int, default=30, help="message limit (pilot: 60)")
    a = p.parse_args()
    if not a.task and not (a.query and a.as_of):
        p.error("give a query and --as-of, or --task")
    run(a.query, a.as_of, a.task, a.model, a.limit)


if __name__ == "__main__":
    main()
