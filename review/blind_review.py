"""Blind review of the other person's tasks (step 4 of the pilot plan).

1. sheet:   python review/blind_review.py sheet Ciara er-analyst-0001 hf-pm-0001 ...
            Writes review/<reviewer>_answers.csv with only id, as_of, query and inputs,
            so you answer from the query alone. Fill in the `answer` column.
2. compare: python review/blind_review.py compare review/Ciara_answers.csv
            Shows each answer next to the gold, tolerance and pass rules. Open this
            only after answering everything.
3. approve: python review/blind_review.py approve Ciara er-analyst-0001 ...
            Adds the reviewer to reviewed_by for tasks whose answer matched.
            A mismatch means the query is ambiguous or the gold is wrong: fix it first.
"""

import csv
import json
import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def load(task_id):
    return json.loads((REPO / "tasks" / f"{task_id}.json").read_text(encoding="utf-8"))


def sheet(reviewer, ids):
    out = REPO / "review" / f"{reviewer}_answers.csv"
    if out.exists():
        sys.exit(f"{out} already exists; delete it first if you want a fresh sheet.")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "as_of", "query", "inputs", "answer", "notes"])
        for i in ids:
            t = load(i)
            w.writerow([i, t["as_of"], t["query"], "; ".join(t.get("inputs", [])), "", ""])
    print(f"Wrote {out} with {len(ids)} tasks. Answer from the query alone.")


def compare(path):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    blank = [r["id"] for r in rows if not r["answer"].strip()]
    if blank:
        sys.exit(f"Answer every task before comparing. Still blank: {blank}")
    for r in rows:
        t = load(r["id"])
        print("=" * 80)
        print(f"{r['id']}  ({t['category']})  as_of {t['as_of']}")
        print(textwrap.fill("QUERY:  " + t["query"], 80, subsequent_indent="        "))
        print(textwrap.fill("YOURS:  " + r["answer"], 80, subsequent_indent="        "))
        print("GOLD:   " + json.dumps(t["gold"])[:600])
        print("TOL:    " + json.dumps(t.get("tolerance")))
        for rule in t.get("pass_rule") or []:
            print(textwrap.fill("PASS:   " + rule, 80, subsequent_indent="        "))
    print("=" * 80)
    print("Approve the matches: python review/blind_review.py approve <reviewer> <ids...>")


def approve(reviewer, ids):
    for i in ids:
        path = REPO / "tasks" / f"{i}.json"
        t = json.loads(path.read_text(encoding="utf-8"))
        if reviewer not in t["reviewed_by"]:
            t["reviewed_by"].append(reviewer)
            path.write_text(json.dumps(t, indent=2) + "\n", encoding="utf-8")
        print(f"{i}: reviewed_by = {t['reviewed_by']}")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("sheet", "compare", "approve"):
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "compare":
        compare(sys.argv[2])
    elif cmd == "sheet":
        sheet(sys.argv[2], sys.argv[3:])
    else:
        approve(sys.argv[2], sys.argv[3:])
