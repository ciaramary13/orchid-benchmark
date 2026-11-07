"""Blind hand grades of a pilot sample (B2): a second student grades >= 30 of the 60 traces.

1. sheet:   python review/hand_grade_sample.py sheet James
            Writes review/<grader>_hand_grades.csv: 30 traces, half of each category, in
            random order, models shown as A/B, with no automatic or other hand grades.
            Each row has the question, gold, tolerance, pass rules, any rubric, the answer
            and the tool calls. Fill `hand_grade` with pass or fail (and `notes` if useful).
2. compare: python review/hand_grade_sample.py compare James
            Copies the grades into hand_grade_<grader> in review/hand_grades_2026-10-24.csv
            and prints agreement (and Cohen's kappa) with Ciara and the automatic grader.
"""

import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GRADES = REPO / "review" / "hand_grades_2026-10-24.csv"
SEED = 20261103


def load_grades():
    with open(GRADES, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sample(rows):
    """Half of each category, then shuffled; models labelled A/B at random per row."""
    rng = random.Random(SEED)
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)
    picked = []
    for cat in sorted(by_cat):
        group = sorted(by_cat[cat], key=lambda r: (r["task_id"], r["model"]))
        picked += rng.sample(group, len(group) // 2)
    rng.shuffle(picked)
    return [(r, rng.choice("AB")) for r in picked]


def sheet(grader):
    out = REPO / "review" / f"{grader}_hand_grades.csv"
    if out.exists():
        sys.exit(f"{out} already exists; delete it first if you want a fresh sheet.")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["row", "task_id", "model", "category", "query", "gold", "tolerance", "pass_rule",
                    "rubric", "stopped_by", "answer", "tool_calls", "hand_grade", "notes"])
        for n, (r, label) in enumerate(sample(load_grades()), 1):
            t = json.loads((REPO / "tasks" / f"{r['task_id']}.json").read_text(encoding="utf-8"))
            w.writerow([n, r["task_id"], label, r["category"], t["query"], json.dumps(t["gold"]),
                        json.dumps(t.get("tolerance")), " | ".join(t.get("pass_rule") or []),
                        " | ".join(f"{c['points']} pts: {c['criterion']}" for c in t.get("rubric") or []),
                        r["stopped_by"], r["answer"], r["tool_calls"], "", ""])
    print(f"Wrote {out}: 30 traces. Grade each pass or fail; don't open the other grades first.")


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(k) / n) * (b.count(k) / n) for k in ("pass", "fail"))
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def compare(grader):
    with open(REPO / "review" / f"{grader}_hand_grades.csv", newline="", encoding="utf-8") as f:
        mine = list(csv.DictReader(f))
    bad = [r["row"] for r in mine if r["hand_grade"].strip().lower() not in ("pass", "fail")]
    if bad:
        sys.exit(f"Grade every row pass or fail first. Still missing or unclear: rows {bad}")
    rows = load_grades()
    order = [r for r, _ in sample(rows)]
    col = f"hand_grade_{grader.lower()}"
    if col not in rows[0]:
        sys.exit(f"No column {col} in {GRADES.name}")
    for r, m in zip(order, mine):
        assert r["task_id"] == m["task_id"], "sheet rows don't match the sample; was the sheet edited?"
        r[col] = m["hand_grade"].strip().lower()
        if m["notes"].strip():
            r["notes"] = "; ".join(x for x in (r["notes"], f"{grader}: {m['notes'].strip()}") if x)
    with open(GRADES, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    graded = [r for r in order]
    for other in ("hand_grade_ciara", "auto_grade"):
        a = [r[col] for r in graded]
        b = [r[other] for r in graded]
        agree = sum(x == y for x, y in zip(a, b))
        print(f"{grader} vs {other}: {agree}/{len(a)} agree, kappa {kappa(a, b):.2f}")
        for r in graded:
            if r[col] != r[other]:
                print(f"   differs: {r['task_id']} ({r['model']}): {grader} {r[col]}, {other} {r[other]}")
    print(f"Wrote {col} into {GRADES.name}")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("sheet", "compare"):
        sys.exit(__doc__)
    sheet(sys.argv[2]) if sys.argv[1] == "sheet" else compare(sys.argv[2])
