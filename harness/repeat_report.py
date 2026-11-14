"""Summarise repeated runs (pilot 2: 30 tasks x 3 runs per model).

    python -m harness.repeat_report logs/pilot2

Every run is re-graded with the current grader. Per model, and per model and category:
- pass@1: the share of individual runs that pass (mean over tasks of each task's pass rate),
  with a 95% interval from the spread across tasks;
- pass@3: tasks passing at least once in 3 runs;
- at least 2 of 3: tasks passing in most runs;
- pass^3: tasks passing in all 3 runs (consistency);
  the three task-level shares get 95% Wilson intervals.
Also: correctness vs format (runs with no JSON block go to a judge), capped runs, tokens, and
the tasks whose result changed between runs. Writes review/<log dir name>_summary.md and a CSV with
one row per run.
"""

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

from inspect_ai.log import list_eval_logs, read_eval_log

from harness.grading import grade

REPO = Path(__file__).resolve().parents[1]


def wilson(k, n, z=1.96):
    """95% Wilson interval for k successes out of n, as (low, high)."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def summarise(runs):
    """runs: dicts with task_id and passed. Task-level and run-level pass measures."""
    by_task = defaultdict(list)
    for r in runs:
        by_task[r["task_id"]].append(bool(r["passed"]))
    n = len(by_task)
    rates = [sum(v) / len(v) for v in by_task.values()]
    mean = sum(rates) / n if n else 0.0
    sd = math.sqrt(sum((x - mean) ** 2 for x in rates) / (n - 1)) if n > 1 else 0.0
    half = 1.96 * sd / math.sqrt(n) if n else 0.0
    counts = {
        "pass_at_3": sum(any(v) for v in by_task.values()),
        "at_least_2": sum(sum(v) >= 2 for v in by_task.values()),
        "pass_hat_3": sum(all(v) for v in by_task.values()),
    }
    out = {"tasks": n, "runs": len(runs), "pass_at_1": mean,
           "pass_at_1_ci": (max(0.0, mean - half), min(1.0, mean + half)),
           "flipped": sorted(t for t, v in by_task.items() if 0 < sum(v) < len(v))}
    for k, c in counts.items():
        out[k] = c
        out[k + "_ci"] = wilson(c, n)
    return out


def runs_from_logs(log_dir):
    """One row per run, newest complete log per model."""
    logs = {}
    for info in sorted(list_eval_logs(log_dir), key=lambda i: i.name):
        log = read_eval_log(info.name)
        if log.samples:
            logs[log.eval.model] = log
    rows = []
    for model, log in logs.items():
        for s in log.samples:
            answer = s.output.completion if s.output else ""
            g = grade(s.id, answer)
            usage = list((s.model_usage or {}).values())
            rows.append({
                "model": model.removeprefix("openrouter/"),
                "task_id": s.id,
                "epoch": s.epoch,
                "category": s.metadata.get("category"),
                "passed": g["passed"],
                # a run cut off at the message limit has no final answer for a judge to check
                "correct": "no" if s.limit else {True: "yes", False: "no", None: "judge"}[g["correct"]],
                "format": g["format"],
                "capped": bool(s.limit),
                "reason": g.get("reason") or "",
                "input_tokens": sum(u.input_tokens + (u.input_tokens_cache_read or 0) for u in usage),
                "output_tokens": sum(u.output_tokens for u in usage),
                "seconds": round(s.total_time or 0, 1),
                "log": Path(log.location).name,
            })
    return rows


def pct(x):
    return f"{100 * x:.0f}%"


def table(groups):
    lines = ["| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |",
             "|---|---|---|---|---|---|"]
    for name, runs in groups:
        m = summarise(runs)
        lo, hi = m["pass_at_1_ci"]
        cells = [f"{m[k]}/{m['tasks']}" for k in ("pass_at_3", "at_least_2", "pass_hat_3")]
        lines.append(f"| {name} | {m['runs']} | {pct(m['pass_at_1'])} ({pct(lo)}–{pct(hi)}) | "
                     + " | ".join(cells) + " |")
    return lines


def report(rows, title):
    models = sorted({r["model"] for r in rows})
    out = [f"# {title}", "",
           "Automatic grader only; no judge or human review. pass@1 = share of single runs passing; "
           "pass@3 = task passes at least once in 3 runs; pass^3 = task passes in all 3.", "",
           "## By model", ""]
    out += table([(m, [r for r in rows if r["model"] == m]) for m in models])
    out += ["", "## By model and category", ""]
    cats = sorted({r["category"] for r in rows})
    out += table([(f"{m} · {c}", [r for r in rows if r["model"] == m and r["category"] == c])
                  for m in models for c in cats])
    out += ["", "## Correctness, format, caps and tokens (per run)", "",
            "| Model | Correct | Wrong | Judge needed (no JSON) | Format ok | Capped | Input tokens | Output tokens |",
            "|---|---|---|---|---|---|---|---|"]
    for m in models:
        rs = [r for r in rows if r["model"] == m]
        c = lambda col, val: sum(r[col] == val for r in rs)
        out.append(f"| {m} | {c('correct', 'yes')} | {c('correct', 'no')} | {c('correct', 'judge')} | "
                   f"{c('format', 'json')} | {sum(r['capped'] for r in rs)} | "
                   f"{sum(r['input_tokens'] for r in rs):,} | {sum(r['output_tokens'] for r in rs):,} |")
    out += ["", "## Tasks whose result changed between runs", ""]
    for m in models:
        flipped = summarise([r for r in rows if r["model"] == m])["flipped"]
        out.append(f"- **{m}:** {', '.join(f'`{t}`' for t in flipped) or 'none'}")
    return "\n".join(out) + "\n"


def main(log_dir):
    rows = runs_from_logs(log_dir)
    if not rows:
        sys.exit(f"No runs in {log_dir}")
    name = Path(log_dir).name
    md = report(rows, f"Repeated runs: {name}")
    print(md)
    (REPO / "review" / f"{name}_summary.md").write_text(md, encoding="utf-8")
    with open(REPO / "review" / f"{name}_runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote review/{name}_summary.md and review/{name}_runs.csv ({len(rows)} runs)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "logs/pilot2")
