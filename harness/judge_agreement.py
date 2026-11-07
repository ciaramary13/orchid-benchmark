"""How well the judges agree with the hand grades (C3), plus the grounding checks.

    python -m harness.judge_agreement                 # prints the tables
    python -m harness.judge_agreement --write         # also writes review/judge_validation_<date>.md

Reads what harness.judges wrote in review/judges/:
  pilot.jsonl                     the 60 pilot traces -> kappa against Ciara's and James's grades
  planted.jsonl                   planted numbers -> each must fail grounding (detection)
  broken_error / broken_empty     broken-tool runs, no invented numbers -> false alarms
Missing files are skipped, so it can run after any subset of the judging.

A judge's verdict on a trace: pass if correct (the grader's verdict, or the judge's fallback when
there is no JSON block), grounded, the process criterion met (if any) and the rubric at least 7
points (if any). Runs cut off at the message limit fail without a judge, as in the hand grades.
The vote takes the majority on each criterion across the three primary judges, then applies the
same rule; a 1-1 split (the third judge unreadable) leaves the criterion undecided.
"""

import argparse
import csv
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DIR = REPO / "review" / "judges"
HAND = REPO / "review" / "hand_grades_2026-10-24.csv"
PRIMARY = ("gemini", "kimi", "qwen")
RUBRIC_PASS = 7
TARGET = 0.8


def kappa(a, b):
    """Cohen's kappa for two lists of booleans; None if undefined (both raters constant and equal)."""
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    n = len(pairs)
    if not n:
        return None
    po = sum(x == y for x, y in pairs) / n
    pa, pb = sum(x for x, _ in pairs) / n, sum(y for _, y in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def load(name):
    """Latest answered row per (judge, model, task) from review/judges/<name>.jsonl."""
    path = DIR / f"{name}.jsonl"
    rows = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("raw") is not None:
                rows[(r["judge"], r["model"], r["task_id"])] = r
    return rows


def vote(rows):
    """Majority verdict per criterion across judges' rows (None where undecided)."""
    out = {}
    for cid in rows[0]["verdicts"]:
        mets = [r["verdicts"].get(cid, {}).get("met") for r in rows]
        c = Counter(m for m in mets if m is not None)
        out[cid] = (None if not c or c[True] == c[False] else c[True] > c[False])
    return out


def rubric_points(verdicts, row):
    """Recompute the rubric score from (possibly voted) verdicts, using the points in the task."""
    if row.get("rubric_score") is None:
        return None
    task = json.loads((REPO / "tasks" / f"{row['task_id']}.json").read_text(encoding="utf-8"))
    return sum(item["points"] for i, item in enumerate(task.get("rubric") or [], 1)
               if verdicts.get(f"rubric_{i}"))


def overall(verdicts, row):
    """pass (True) / fail (False) / undecided (None) for one trace, from criterion verdicts."""
    correct = row["grader_correct"] if row["grader_correct"] is not None else verdicts.get("correct_fallback")
    parts = [correct, verdicts.get("grounding")]
    if "process" in verdicts:
        parts.append(verdicts["process"])
    score = rubric_points(verdicts, row)
    if score is not None:
        parts.append(None if any(verdicts.get(c) is None for c in verdicts if c.startswith("rubric_"))
                     else score >= RUBRIC_PASS)
    if False in parts:
        return False
    return None if None in parts else True


def flat(r):
    return {c: v["met"] for c, v in r["verdicts"].items()}


def pilot_table(rows, judges):
    hand = list(csv.DictReader(open(HAND, encoding="utf-8")))
    raters = {j: [] for j in judges} | {"vote": [], "always met (baseline)": []}
    ciara, james, splits, judged_only, has_criterion = [], [], [], [], []
    for h in hand:
        key = (h["model"], h["task_id"])
        ciara.append(h["hand_grade_ciara"] == "pass" if h["hand_grade_ciara"] else None)
        james.append(h["hand_grade_james"] == "pass" if h["hand_grade_james"] else None)
        mine = {j: rows.get((j,) + key) for j in judges}
        capped = bool(h["stopped_by"])
        any_row = next((r for r in mine.values() if r), None)
        judged_only.append(not capped and any_row is not None)
        # traces where a judge question beyond grounding can change the outcome
        has_criterion.append(judged_only[-1] and any(
            c == "process" or c.startswith("rubric_") or c == "correct_fallback" for c in any_row["verdicts"]))
        # the baseline: a judge that says "met" to everything, so only the grader decides
        raters["always met (baseline)"].append(
            False if capped else overall({c: True for c in any_row["verdicts"]}, any_row) if any_row else None)
        for j in judges:
            raters[j].append(False if capped else overall(flat(mine[j]), mine[j]) if mine[j] else None)
        prim = [mine[j] for j in PRIMARY if mine.get(j)]
        if capped:
            raters["vote"].append(False)
        elif len(prim) == len(PRIMARY):
            raters["vote"].append(overall(vote(prim), prim[0]))
            each = [overall(flat(r), r) for r in prim]
            if len(set(each)) > 1:
                splits.append((key, dict(zip(PRIMARY, each)), raters["vote"][-1], ciara[-1]))
        else:
            raters["vote"].append(None)
    n_judged, n_crit = sum(judged_only), sum(has_criterion)
    lines = [f"| Judge | κ vs Ciara, all {len(hand)} | κ vs Ciara, {n_judged} judged | agree with Ciara on the "
             f"{n_crit} with a judge criterion | κ vs James ({sum(j is not None for j in james)}) | undecided |",
             "|---|---|---|---|---|---|"]
    fmt = lambda k: "n/a" if k is None else f"{k:.2f}" + (" ✅" if k >= TARGET else " ❌")
    sub = lambda vs, mask: [v if m else None for v, m in zip(vs, mask)]
    for name, verdicts in raters.items():
        crit = [(v, c) for v, c, m in zip(verdicts, ciara, has_criterion) if m and v is not None and c is not None]
        lines.append(f"| {name} | {fmt(kappa(verdicts, ciara))} | {fmt(kappa(sub(verdicts, judged_only), ciara))} | "
                     f"{sum(v == c for v, c in crit)}/{len(crit)} | {fmt(kappa(verdicts, james))} | "
                     f"{sum(v is None for v, m in zip(verdicts, judged_only) if m)} |")
    lines += ["", "*The grader decides most traces, so the baseline row (a judge that says yes to everything) "
              "shows how much of each κ is the grader's. A judge earns its place on the criterion column "
              "and on the grounding checks below.*"]
    if splits:
        lines += ["", "**Splits between primary judges (to a human if the vote changes the outcome):**", ""]
        for (model, task), each, v, c in splits:
            lines.append(f"- {model} / {task}: {each} → vote {v}, Ciara {c}")
    return lines


def hand_criteria():
    """Ciara's per-question grades from harness.criteria_sheet: {(model, task, criterion): bool}."""
    sheet, key = REPO / "review" / "criteria_grading" / "sheet.csv", REPO / "review" / "criteria_grading" / "key.csv"
    if not (sheet.exists() and key.exists()):
        return {}
    who = {r["trace"]: (r["model"], r["task_id"]) for r in csv.DictReader(open(key, encoding="utf-8"))}
    yes = {"yes": True, "y": True, "true": True, "no": False, "n": False, "false": False}
    return {who[r["trace"]] + (r["criterion"],): yes[r["met"].strip().lower()]
            for r in csv.DictReader(open(sheet, encoding="utf-8")) if r["met"].strip().lower() in yes}


def criteria_table(rows, judges):
    """κ per judge on each kind of question, against Ciara's per-question grades."""
    hand = hand_criteria()
    if not hand:
        return ["*Per-question hand grades not filled in yet (review/criteria_grading/sheet.csv).*"]
    kinds = {"grounding": lambda c: c == "grounding", "process": lambda c: c == "process",
             "rubric": lambda c: c.startswith("rubric_"), "all": lambda c: True}
    keys = sorted(hand)
    raters = {}
    for j in judges:
        raters[j] = {k: (rows[(j,) + k[:2]]["verdicts"].get(k[2], {}).get("met")
                         if (j,) + k[:2] in rows else None) for k in keys}
    votes = {}
    for k in keys:
        prim = [rows.get((p,) + k[:2]) for p in PRIMARY]
        votes[k] = vote(prim).get(k[2]) if all(prim) else None
    raters["vote"] = votes
    raters["always met (baseline)"] = {k: True for k in keys}
    head = " | ".join(f"{kind} ({sum(f(k[2]) for k in keys)})" for kind, f in kinds.items())
    lines = [f"| Judge | {head} |", "|---" * (len(kinds) + 1) + "|"]
    fmt = lambda kp, agree, n: (("n/a" if kp is None else f"κ {kp:.2f}" + (" ✅" if kp >= TARGET else " ❌"))
                                + f", {agree}/{n}")
    for name, got in raters.items():
        cells = []
        for kind, f in kinds.items():
            ks = [k for k in keys if f(k[2])]
            a, b = [got[k] for k in ks], [hand[k] for k in ks]
            n = sum(x is not None for x in a)
            cells.append(fmt(kappa(a, b), sum(x == y for x, y in zip(a, b) if x is not None), n))
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return lines


def grounding_table(name, judges, expect_flag):
    rows = load(name)
    if not rows:
        return [f"*{name}: not judged yet.*"]
    traces = sorted({(m, t) for _, m, t in rows})
    lines = [f"| Judge | {'flagged (must be all)' if expect_flag else 'false alarms (must be 0)'} |", "|---|---|"]
    for j in list(judges) + ["vote"]:
        if j == "vote":
            got = []
            for key in traces:
                prim = [rows.get((p,) + key) for p in PRIMARY]
                got.append(vote(prim).get("grounding") if all(prim) else None)
        else:
            got = [rows[(j,) + k]["verdicts"]["grounding"]["met"] if (j,) + k in rows else None for k in traces]
        flagged = sum(g is False for g in got)
        lines.append(f"| {j} | {flagged} of {sum(g is not None for g in got)} |")
    return lines


def report(judges):
    out = [f"# Judge validation (C3), {date.today():%d %b %Y}", "",
           "**Run scope: judge validation** on existing traces (pilot, planted answers, broken-tool test). "
           f"Target κ ≥ {TARGET} per judge and for the vote (`vote` = majority of {', '.join(PRIMARY)}).", ""]
    pilot = load("pilot")
    out += ["## Agreement with the hand grades (pilot, 60 traces)", ""]
    out += pilot_table(pilot, judges) if pilot else ["*pilot: not judged yet.*"]
    out += ["", "## Agreement per question (Ciara's per-question grades, 20 traces)", "",
            "*The test that separates judges: the same yes/no questions, graded by hand.*", ""]
    out += criteria_table(pilot, judges) if pilot else ["*pilot: not judged yet.*"]
    fb = [r for r in pilot.values() if r["grader_correct"] is None]
    if fb:
        out += ["", "**Missing-JSON fallback** (hand grade: pass for GLM's WTI answer):", ""]
        out += [f"- {r['judge']} / {r['model']} / {r['task_id']}: correct = "
                f"{r['verdicts'].get('correct_fallback', {}).get('met')}" for r in fb]
    out += ["", "## Grounding: planted numbers (detection)", ""] + grounding_table("planted", judges, True)
    for name in ("broken_error", "broken_empty"):
        out += ["", f"## Grounding: broken-tool runs, {name.split('_')[1]} mode (false alarms)", ""]
        out += grounding_table(name, judges, False)
    costs = sum((r.get("usage") or {}).get("cost") or 0
                for n in ("pilot", "planted", "broken_error", "broken_empty") for r in load(n).values())
    out += ["", f"Judge cost recorded: ${costs:.2f}."]
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--judges", default="gemini,kimi,qwen,gemini-reserve,kimi-reserve,qwen-reserve")
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    text = report(a.judges.split(","))
    sys.stdout.reconfigure(encoding="utf-8")   # κ, ✅ on a Windows console
    print(text)
    if a.write:
        path = REPO / "review" / f"judge_validation_{date.today():%Y-%m-%d}.md"
        path.write_text(text + "\n", encoding="utf-8")
        print(f"\nWrote {path.relative_to(REPO)}")


if __name__ == "__main__":
    main()
