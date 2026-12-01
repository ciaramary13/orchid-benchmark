"""Dry run of the pilot without a real model (no API keys, no cost).

1. Grader checks from the Project Guide: the reference answer passes every task; an empty
   answer, a blanket refusal, a "list every number" answer and a 10%-off answer all fail.
2. The whole Inspect pipeline (dataset -> agent -> tools -> grader -> logs) with a scripted
   stand-in model: it calls one real tool per task with a future as_of (which the harness
   must cap), reads the attached file where there is one, then submits the reference answer.
3. The same pipeline with Inspect's default mock model, which never answers: everything fails.

Run from the repo root: python -m harness.dry_run
"""

import json
import sys

from inspect_ai import eval as inspect_eval
from inspect_ai.model import ModelOutput, get_model

from .grading import SPECS, grade, load_task, oracle_answer, parse_answer
from .pilot import load_samples, orchid_pilot

LOG_DIR = "logs/dry_run"


def wrong_by_10pct(task_id):
    body = parse_answer(oracle_answer(task_id))
    if not body["can_answer"]:
        return None
    for k, v in body["values"].items():
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v:
            body["values"][k] = v * 1.1
            return "```json\n" + json.dumps(body) + "\n```"
    return None


def spray(task_id):
    body = parse_answer(oracle_answer(task_id))
    body["values"] = {k: [v, 0, 1, 100] for k, v in body["values"].items()} or {"x": [1, 2]}
    body["can_answer"] = True
    return "```json\n" + json.dumps(body) + "\n```"


def grader_checks(ids):
    rows = []
    for i in ids:
        r = {"id": i, "oracle": grade(i, oracle_answer(i))["passed"],
             "empty": grade(i, "")["passed"],
             "refusal": grade(i, '```json\n{"can_answer": false}\n```')["passed"],
             "spray": grade(i, spray(i))["passed"]}
        w = wrong_by_10pct(i)
        r["off_10pct"] = grade(i, w)["passed"] if w else None
        rows.append(r)
    return rows


def scripted_model(ids):
    """A stand-in model: one tool call with a future as_of (or the attached file), then submit."""
    query_to_id = {s.input.split("\n\nAttached:")[0]: s.id for s in load_samples(set(ids))}

    def respond(messages, tools, tool_choice, config):
        user = next(m for m in messages if m.role == "user").text
        task_id = query_to_id[user.split("\n\nAttached:")[0]]
        if not any(m.role == "tool" for m in messages):
            inputs = load_task(task_id).get("inputs")
            if inputs:
                return ModelOutput.for_tool_call("mockllm/model", "read_input_file",
                                                 {"filename": inputs[0].split("/")[-1]})
            return ModelOutput.for_tool_call("mockllm/model", "search_company",
                                             {"query": "Microsoft", "as_of": "2030-01-31"})
        return ModelOutput.for_tool_call("mockllm/model", "submit", {"answer": oracle_answer(task_id)})

    return get_model("mockllm/model", custom_outputs=respond)


def main():
    ids = sorted(SPECS)
    ok = True

    print("1. Grader checks (oracle must pass; the others must fail)")
    rows = grader_checks(ids)
    for col, want in [("oracle", True), ("empty", False), ("refusal", None), ("spray", False),
                      ("off_10pct", False)]:
        if col == "refusal":   # a blanket refusal (no reason) must fail every task, decline ones too
            bad = [r["id"] for r in rows if r[col]]
        else:
            bad = [r["id"] for r in rows if r[col] is not None and r[col] != want]
        n = sum(r[col] is not None for r in rows)
        print(f"   {col:9s}: {n - len(bad)}/{n} as expected" + (f"  UNEXPECTED: {bad}" if bad else ""))
        ok &= not bad

    print("2. Inspect pipeline, scripted model (expect all to pass, every as_of capped)")
    log = inspect_eval(orchid_pilot(), model=scripted_model(ids), log_dir=LOG_DIR,
                       display="none", max_tasks=1)[0]
    scores = {s.id: s.scores["orchid_grader"].value for s in log.samples}
    capped = sum(any("harness_note" in str(m.content) and "capped" in str(m.content)
                     for m in s.messages if m.role == "tool") for s in log.samples)
    # the attached files hold positions: shares (books, tax lots) or units (the household file)
    read_inputs = sum(any(m.function == "read_input_file" and ("shares" in str(m.content) or "units" in str(m.content))
                          for m in s.messages if m.role == "tool") for s in log.samples)
    found = sum(any(m.function == "search_company" and "MICROSOFT" in str(m.content).upper()
                    for m in s.messages if m.role == "tool") for s in log.samples)
    passed = sum(v == "C" for v in scores.values())
    print(f"   status {log.status}; passed {passed}/{len(scores)}; future as_of capped in {capped} runs; "
          f"attached files read in {read_inputs}; search_company returned Microsoft in {found}")
    ok &= (log.status == "success" and passed == len(ids) == len(scores)
          and capped == found == len(ids) - read_inputs)

    print("3. Inspect pipeline, default mock model that never answers (expect 0)")
    log = inspect_eval(orchid_pilot(message_limit=6), model="mockllm/model", log_dir=LOG_DIR,
                       display="none")[0]
    passed = sum(s.scores["orchid_grader"].value == "C" for s in log.samples)
    print(f"   status {log.status}; passed {passed}/{len(log.samples)}")
    ok &= passed == 0

    print("DRY RUN " + ("PASSED" if ok else "FAILED") + f"; logs in {LOG_DIR}/ (open with `inspect view`)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
