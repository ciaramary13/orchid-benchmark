"""Combine pilot 2 (30 tasks) with the December expansion (60 new tasks) into the 90-task results.

    python -m harness.repeat_report logs/expansion_james   # first, per batch: writes
    python -m harness.repeat_report logs/expansion_ciara   #   review/expansion_<batch>_runs.csv
    python -m harness.combine_results                      # then: the 90-task summary and charts

Pilot 2's runs are reused, not rerun (agreed with Orchid, 1 Dec). Both sets used the same
models, tools and settings, 3 runs per task. The expansion ran in batches (James's 31 tasks
first, Ciara's 29 after her review fixes), each in its own log folder; every
review/expansion*_runs.csv is read as part of the expansion. Writes:
- review/combined_runs.csv: one row per run, with a `set` column (pilot2 / expansion);
- review/combined_summary.md: pass@1 with its 95% interval, pass@3, at least 2 of 3 and pass^3,
  by model, by model and category, by model and firm area, and pilot-2 vs new tasks;
- review/figures/combined/: pass_rates.png, categories.png, consistency.png for the deck.
Before writing, it checks that no task is in both sets and that every model has 3 runs of
every task; any gap is printed (and stops the script unless --allow-gaps is given).
Automatic grader only, as in pilot2_summary.md; the failure-cause chart needs the new failure
reviews and is not drawn here.
"""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

from harness import report_charts
from harness.repeat_report import report, summarise, table

REPO = Path(__file__).resolve().parents[1]
REVIEW = REPO / "review"
def default_sets():
    """Pilot 2, then every expansion batch's per-run file."""
    batches = sorted(REVIEW.glob("expansion*_runs.csv"))
    if not batches:
        sys.exit("no review/expansion*_runs.csv: run `python -m harness.repeat_report logs/expansion_<batch>` first")
    return [("pilot2", REVIEW / "pilot2_runs.csv")] + [("expansion", p) for p in batches]
AREAS = {"wm": "Wealth management", "er": "Equity research", "pe": "Private equity", "hf": "Hedge funds"}


def load(sets=None):
    rows = []
    for name, path in sets or default_sets():
        if not path.exists():
            sys.exit(f"missing {path}")
        print(f"reading {path.name} as {name}")
        for r in csv.DictReader(open(path, encoding="utf-8")):
            r["set"] = name
            rows.append(r)
    return rows


def problems(rows):
    """Tasks in both sets, and model x task pairs without exactly 3 runs (which also catches a
    task run in two expansion batches: 6 runs)."""
    out = []
    tasks = defaultdict(set)
    for r in rows:
        tasks[r["set"]].add(r["task_id"])
    names = sorted(tasks)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            both = tasks[a] & tasks[b]
            if both:
                out.append(f"in both {a} and {b}: {', '.join(sorted(both))}")
    all_tasks = set().union(*tasks.values())
    runs = Counter((r["model"], r["task_id"]) for r in rows)
    for model in sorted({r["model"] for r in rows}):
        for t in sorted(all_tasks):
            if runs[(model, t)] != 3:
                out.append(f"{model} has {runs[(model, t)]} runs of {t}")
    return out


def area(task_id):
    return AREAS.get(task_id.split("-")[0], task_id.split("-")[0])


def combined_report(rows):
    n = len({r["task_id"] for r in rows})
    md = report(rows, f"Combined results: {n} tasks (pilot 2 + December expansion)")
    md = md.replace("## By model and category",
                    "## By model and set (pilot-2 tasks vs new tasks)\n\n"
                    + "\n".join(table([(f"{m} · {s}", [r for r in rows if r["model"] == m and r["set"] == s])
                                       for m in sorted({r["model"] for r in rows})
                                       for s in ("pilot2", "expansion") if any(r["set"] == s for r in rows)]))
                    + "\n\n## By model and firm area\n\n"
                    + "\n".join(table([(f"{m} · {a}", [r for r in rows if r["model"] == m and area(r["task_id"]) == a])
                                       for m in sorted({r["model"] for r in rows})
                                       for a in sorted({area(r["task_id"]) for r in rows})]))
                    + "\n\n## By model and category", 1)
    return md


def main(argv):
    allow_gaps = "--allow-gaps" in argv
    rows = load()
    found = problems(rows)
    for p in found:
        print("CHECK:", p)
    if found and not allow_gaps:
        sys.exit(f"{len(found)} problem(s) above; fix them or rerun with --allow-gaps")
    for r in rows:   # the CSVs hold strings; the summary and charts need numbers and booleans
        r["epoch"] = int(r["epoch"])
        r["passed"] = r["passed"] == "True"
        r["capped"] = r["capped"] == "True"
        r["input_tokens"], r["output_tokens"] = int(r["input_tokens"]), int(r["output_tokens"])
        r["hand_passed"] = r["passed"] or (r["model"], r["task_id"], r["epoch"]) in report_charts.HAND_CORRECT
    md = combined_report(rows)
    print(md)
    (REVIEW / "combined_summary.md").write_text(md, encoding="utf-8")
    fields = ["set"] + [k for k in rows[0] if k not in ("set", "hand_passed")]
    with open(REVIEW / "combined_runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    out = REVIEW / "figures" / "combined"
    # automatic only: the expansion's no-JSON runs aren't hand-checked yet (HAND_CORRECT covers pilot 2)
    report_charts.pass_rates(rows, out, hand=False)
    report_charts.categories(rows, out)
    report_charts.consistency(rows, out)
    for m in sorted({r["model"] for r in rows}):
        s = summarise([r for r in rows if r["model"] == m])
        lo, hi = s["pass_at_1_ci"]
        print(f"{m:35s} pass@1 {100 * s['pass_at_1']:.0f}% ({100 * lo:.0f}–{100 * hi:.0f}%), "
              f"pass^3 {s['pass_hat_3']}/{s['tasks']}")
    print(f"Wrote review/combined_summary.md, review/combined_runs.csv ({len(rows)} runs) "
          f"and review/figures/combined/")


if __name__ == "__main__":
    main(sys.argv[1:])
