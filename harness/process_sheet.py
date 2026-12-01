"""Blind hand grades of the process criterion on pilot-2 traces (report section 8.5, step 1).

    python -m harness.process_sheet logs/pilot2

The per-question sample (harness.criteria_sheet) had no process failures, so its process κ is 0 and
says nothing about whether the judges catch them. This sheet covers every finished pilot-2 run of
the 7 tasks with a process criterion (7 tasks x 4 models x 3 runs = 84): grade the criterion by
hand, commit the sheet, then judge the same runs:

    python -m harness.judges logs/pilot2 --out pilot2_process --hand-sheet review/process_grading/sheet.csv \
        --tasks er-analyst-0004,er-analyst-0005,er-analyst-0006,er-analyst-0007,er-analyst-0010,hf-analyst-0001,hf-pm-0009

That measures false alarms and catches any real failures. Detection is measured separately on
planted process failures (python -m harness.planted logs/pilot2 --kind process).

Writes review/process_grading/:
  sheet.csv    one row per run: fill `met` with yes or no, and a short `evidence` quote
  traces.md    each run, labelled P01..P84 in random order (tool results cut to 2,000 characters)
  key.csv      which model, task and run each label is. Don't open it until the sheet is done.
"""

import csv
import random
import sys
from pathlib import Path

from harness.criteria_sheet import render_md
from harness.judges import cases, criteria
from harness.specs import SPECS

REPO = Path(__file__).resolve().parents[1]
DIR = REPO / "review" / "process_grading"
SEED = 20261127
MAX_RESULT = 2000
PROCESS_TASKS = sorted(t for t, s in SPECS.items() if s.get("judge") and not s["judge"].startswith("rubric:"))


def main(log_dir="logs/pilot2"):
    if (DIR / "sheet.csv").exists():
        sys.exit(f"{DIR / 'sheet.csv'} exists (it may hold your grades); move it first for a fresh one.")
    picked = []
    for model, task_id, epoch, messages, answer, result in cases(log_dir):
        if task_id in PROCESS_TASKS:
            text = next(t for c, t, _ in criteria(task_id, result) if c == "process")
            picked.append((model, task_id, epoch, messages, answer, text))
    random.Random(SEED).shuffle(picked)
    DIR.mkdir(parents=True, exist_ok=True)
    md = ["# Process grading (pilot 2): traces", "",
          "Grade the one question for each run in `sheet.csv` from this file. Model names are hidden. "
          "Judge only the process criterion, not whether the numbers are right.", ""]
    rows, key = [], []
    for i, (model, task_id, epoch, messages, answer, text) in enumerate(picked, 1):
        code = f"P{i:02d}"
        md.append(render_md(code, task_id, messages, answer, MAX_RESULT))
        key.append({"trace": code, "model": model, "task_id": task_id, "epoch": epoch})
        rows.append({"trace": code, "criterion": "process", "points": "", "question": text,
                     "met": "", "evidence": ""})
    (DIR / "traces.md").write_text("\n".join(md), encoding="utf-8")
    for name, data in (("sheet.csv", rows), ("key.csv", key)):
        with open(DIR / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    print(f"Wrote {DIR.relative_to(REPO)}: {len(rows)} runs of {len(PROCESS_TASKS)} tasks "
          f"(expected 84; runs cut off at the message limit have no answer and are left out).")


if __name__ == "__main__":
    main(*sys.argv[1:])
