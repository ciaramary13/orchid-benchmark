"""Per-question hand grades for judge validation (C3).

    python -m harness.criteria_sheet logs/pilot

The pilot's hand grades are pass/fail per trace, and the grader settles almost every trace, so a
judge that says yes to everything already agrees with them (see harness.judge_agreement). To test
the judges themselves, grade the same yes/no questions they answer, on the 20 finished pilot
traces where a question beyond grounding can change the outcome.

Writes review/criteria_grading/:
  sheet.csv    one row per question: fill `met` with yes or no, and a short `evidence` quote
  traces.md    each trace, labelled T01..T20 in random order: question, gold, pass rule, tool
               calls with results (folded), final answer
  key.csv      which model and task each trace is. Don't open it until the sheet is done.

The judges' answers are not shown anywhere here. harness.judge_agreement reads the filled sheet.
"""

import csv
import json
import random
import sys
from pathlib import Path

from harness.grading import load_task
from harness.judges import GROUNDING, cases, criteria

REPO = Path(__file__).resolve().parents[1]
DIR = REPO / "review" / "criteria_grading"
EXTRA = ("process", "correct_fallback")
SEED = 20261107


def needs_hand_grades(items):
    return any(c in EXTRA or c.startswith("rubric_") for c, _, _ in items)


def render_md(code, task_id, messages, answer, max_result=None):
    """One trace as markdown; `max_result` cuts each tool result to that many characters."""
    task = load_task(task_id)
    out = [f"## {code}", "", f"**Question (as of {task['as_of']}):** {task['query']}", ""]
    if task.get("definition"):
        out += [f"**Definition:** {task['definition']}", ""]
    out += [f"**Pass rule:** {'; '.join(task.get('pass_rule') or [])}", "",
            f"**Gold:** `{json.dumps(task['gold'])[:1500]}`", "", "**Trace:**", ""]
    n = 0
    for m in messages:
        if m.role == "assistant":
            if m.text and m.text.strip() and m.text.strip() != answer.strip():
                out += [f"> {m.text.strip()}", ""]
            for tc in m.tool_calls or []:
                n += 1
                out.append(f"{n}. `{tc.function}({json.dumps(tc.arguments, default=str)})`")
        elif m.role == "tool":
            body = m.text if m.text else str(m.content)
            if max_result and len(body) > max_result:
                body = body[:max_result] + f" …[{len(body) - max_result:,} more characters]"
            out +=["", "<details><summary>result</summary>", "", "```", body, "```", "", "</details>", ""]
    out += ["**Final answer:**", "", "```", answer.strip(), "```", "", "---", ""]
    return "\n".join(out)


def main(log_dir="logs/pilot"):
    if (DIR / "sheet.csv").exists():
        sys.exit(f"{DIR / 'sheet.csv'} exists (it may hold your grades); move it first for a fresh one.")
    picked = []
    for model, task_id, _, messages, answer, result in cases(log_dir):
        items = criteria(task_id, result)
        if needs_hand_grades(items):
            picked.append((model, task_id, messages, answer, items))
    random.Random(SEED).shuffle(picked)
    DIR.mkdir(parents=True, exist_ok=True)
    md = ["# Per-question grading: traces", "",
          "Grade each question in `sheet.csv` from this file. Model names are hidden. Grade a "
          "rubric point yes if the answer meets it, regardless of the point value.", "",
          f"**Grounding** (the same rule the judges get): {GROUNDING}", ""]
    rows, key = [], []
    for i, (model, task_id, messages, answer, items) in enumerate(picked, 1):
        code = f"T{i:02d}"
        md.append(render_md(code, task_id, messages, answer))
        key.append({"trace": code, "model": model, "task_id": task_id})
        for cid, text, pts in items:
            if cid == "grounding":
                text = "Every data number in the answer is in, or computed from, a tool result (full rule at the top of traces.md)."
            rows.append({"trace": code, "criterion": cid, "points": "" if pts is None else pts,
                         "question": text, "met": "", "evidence": ""})
    (DIR / "traces.md").write_text("\n".join(md), encoding="utf-8")
    with open(DIR / "sheet.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(DIR / "key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(key[0]))
        w.writeheader()
        w.writerows(key)
    by = {}
    for r in rows:
        kind = "rubric" if r["criterion"].startswith("rubric_") else r["criterion"]
        by[kind] = by.get(kind, 0) + 1
    print(f"Wrote {DIR.relative_to(REPO)}: {len(picked)} traces, {len(rows)} questions {by}.")


if __name__ == "__main__":
    main(*sys.argv[1:])
