"""Summarise pilot logs and write the hand-grading sheet.

    python -m harness.report logs/pilot

Grades every trace with the current grader (the grade at run time is kept beside it).
Prints accuracy per model and per category, then correctness and format separately (agreed
with Orchid, 2 Nov). Writes review/hand_grades_<date>.csv, unless it already exists (it may
hold hand grades): one row
per model x task with the automatic grade, what is left for a judge, the answer and the tool
calls, plus empty columns for each student's hand grade and the first failure tag (the guide's
list: wrong tool or arguments, wrong period, unit or scale error, look-ahead, arithmetic,
hallucinated number, accepted a false premise, gave up or looped).
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

from inspect_ai.log import list_eval_logs, read_eval_log

from harness.grading import grade

REPO = Path(__file__).resolve().parents[1]
FAILURE_TAGS = ("wrong_tool_or_args | wrong_period | unit_or_scale | look_ahead | arithmetic | "
                "hallucinated_number | accepted_false_premise | gave_up_or_looped")


CELL_LIMIT = 32_000   # Excel holds at most 32,767 characters in a cell


def fit_cell(text, limit=CELL_LIMIT):
    """The whole text, unless it is too long for one spreadsheet cell; then the start, marked."""
    if len(text) <= limit:
        return text
    return text[:limit] + f" …[{len(text) - limit:,} more characters; see the log]"


def latest_logs(log_dir):
    """The newest complete log per model."""
    logs = {}
    for info in sorted(list_eval_logs(log_dir), key=lambda i: i.name):
        log = read_eval_log(info.name)
        if log.samples:
            logs[log.eval.model] = log
    return logs


def rows_for(log):
    for s in sorted(log.samples, key=lambda s: s.id):
        score = s.scores.get("orchid_grader") if s.scores else None
        answer = s.output.completion if s.output else ""
        result = grade(s.id, answer)   # the current grader, so grader fixes apply to old traces
        calls = [f"{tc.function}({', '.join(f'{k}={v}' for k, v in tc.arguments.items())})"
                 for m in s.messages if m.role == "assistant" and m.tool_calls for tc in m.tool_calls]
        capped = sum("capped to" in str(m.content) for m in s.messages if m.role == "tool")
        yield {
            "model": log.eval.model.removeprefix("openrouter/"),
            "task_id": s.id,
            "category": s.metadata.get("category"),
            "auto_grade": "pass" if result["passed"] else "fail",
            "auto_reason": result.get("reason") or "",
            # a run cut off at the message limit has no final answer for a judge to check
            "correct": "no" if s.limit else {True: "yes", False: "no", None: "judge"}[result["correct"]],
            "format": result["format"],
            "auto_grade_at_run": {"C": "pass", "I": "fail"}.get(score.value, "error") if score else "error",
            "stopped_by": s.limit.reason if s.limit else "",
            "judge_pending": result.get("judge_pending") or "",
            "n_tool_calls": len(calls),
            "as_of_capped": capped,
            "tokens": s.model_usage and sum(u.total_tokens for u in s.model_usage.values()),
            "seconds": round(s.total_time or 0, 1),
            # the full answer: cutting it to the last 1,500 characters hid parts of long answers
            # from the hand graders (wm-advisor-0004, B5). Only an answer longer than a
            # spreadsheet cell can hold is cut, and the cut is marked.
            "answer": fit_cell(answer),
            "tool_calls": fit_cell(" ; ".join(calls)),
            "hand_grade_james": "", "hand_grade_ciara": "",
            "first_failure_tag": "", "notes": "",
        }


def main(log_dir):
    logs = latest_logs(log_dir)
    rows = [r for log in logs.values() for r in rows_for(log)]
    by = defaultdict(lambda: [0, 0])
    for r in rows:
        for key in (r["model"], f'{r["model"]} | {r["category"]}'):
            by[key][0] += r["auto_grade"] == "pass"
            by[key][1] += 1
    for key in sorted(by):
        p, n = by[key]
        print(f"{key:55s} {p:2d}/{n:2d}")
    print("\nCorrectness and format, separately:")
    for model in sorted({r["model"] for r in rows}):
        mine = [r for r in rows if r["model"] == model]
        done = [r for r in mine if not r["stopped_by"]]
        count = lambda rs, col, val: sum(r[col] == val for r in rs)
        print(f"{model:40s} correct {count(mine, 'correct', 'yes'):2d}/{len(mine)}, "
              f"wrong {count(mine, 'correct', 'no'):2d}, judge needed (no JSON) "
              f"{count(mine, 'correct', 'judge'):2d} | finished {len(done):2d}: format ok "
              f"{count(done, 'format', 'json'):2d}, unclosed fence {count(done, 'format', 'unclosed_fence'):2d}, "
              f"no JSON {count(done, 'format', 'no_json'):2d}")
    date = max(Path(log.location).name[:10] for log in logs.values())
    out = REPO / "review" / f"hand_grades_{date}.csv"
    if out.exists():
        print(f"{out.relative_to(REPO)} already exists (it may hold hand grades); not overwritten.")
        return
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {out.relative_to(REPO)} ({len(rows)} rows). Failure tags: {FAILURE_TAGS}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "logs/pilot")
