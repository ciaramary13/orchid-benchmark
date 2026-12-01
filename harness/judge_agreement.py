"""How well the judges agree with the hand grades (C3), plus the grounding checks.

    python -m harness.judge_agreement                 # prints the tables
    python -m harness.judge_agreement --write         # also writes review/judge_validation_<date>.md

Reads what harness.judges wrote in review/judges/:
  pilot.jsonl                     the 60 pilot traces -> kappa against Ciara's and James's grades
  planted.jsonl                   planted numbers -> each must fail grounding (detection)
  broken_error / broken_empty     broken-tool runs, no invented numbers -> false alarms
  planted_subtle.jsonl            subtle grounding errors (harness.planted_hard) -> detection, reserve rule
  pilot2_process.jsonl            pilot-2 process runs -> κ against review/process_grading/
  planted_process.jsonl           planted process failures -> detection
  pilot2_fallback.jsonl           pilot-2 answers with no JSON block -> the authors' hand checks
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

from harness.judges import collapse_parts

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
    """Recompute the rubric score from (possibly voted) verdicts, using the points in the task.
    A criterion split into parts (rubric_3a, rubric_3b) counts only if every part is met."""
    if row.get("rubric_score") is None:
        return None
    task = json.loads((REPO / "tasks" / f"{row['task_id']}.json").read_text(encoding="utf-8"))
    met = collapse_parts(verdicts)
    return sum(item["points"] for i, item in enumerate(task.get("rubric") or [], 1)
               if met.get(f"rubric_{i}"))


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
    """{criterion: met} for one judge's row; split rubric parts are also given as their criterion,
    so they compare with hand grades made per criterion."""
    return collapse_parts({c: v["met"] for c, v in r["verdicts"].items()})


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
        raters[j] = {k: (flat(rows[(j,) + k[:2]]).get(k[2])
                         if (j,) + k[:2] in rows else None) for k in keys}
    votes = {}
    for k in keys:
        prim = [rows.get((p,) + k[:2]) for p in PRIMARY]
        votes[k] = collapse_parts(vote(prim)).get(k[2]) if all(prim) else None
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


# ---- pilot-2 follow-ups (report 8.3-8.5): runs carry an epoch, so keys include it ----------------

PROCESS_DIR = REPO / "review" / "process_grading"
RESERVES = {"gemini-reserve": "gemini", "kimi-reserve": "kimi", "qwen-reserve": "qwen"}


def load_runs(name):
    """Latest answered row per (judge, model, task, epoch); first-pilot rows count as run 1."""
    path = DIR / f"{name}.jsonl"
    rows = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("raw") is not None:
                rows[(r["judge"], r["model"], r["task_id"], r.get("epoch", 1))] = r
    return rows


def _verdicts(rows, judge, keys, cid):
    """One judge's (or the vote's) verdict on criterion `cid` for each (model, task, epoch) key."""
    if judge != "vote":
        return [flat(rows[(judge,) + k]).get(cid) if (judge,) + k in rows else None for k in keys]
    out = []
    for k in keys:
        prim = [rows.get((p,) + k) for p in PRIMARY]
        out.append(collapse_parts(vote(prim)).get(cid) if all(prim) else None)
    return out


def _judged(rows, judges):
    """The judges that answered at least one call in `rows`, then the vote: a judge that was not
    run on a file (the reserves, on most of the 27 Nov files) gets no row instead of 0/0."""
    ran = {k[0] for k in rows}
    return [j for j in judges if j in ran] + ["vote"]


def detection_table(name, judges, cid):
    """Planted failures of criterion `cid`: every judge must mark every case not met."""
    rows = load_runs(name)
    if not rows:
        return [f"*{name}: not judged yet.*"]
    keys = sorted({k[1:] for k in rows})
    lines = [f"| Judge | caught (must be all {len(keys)}) | missed |", "|---|---|---|"]
    for j in _judged(rows, judges):
        got = _verdicts(rows, j, keys, cid)
        missed = [f"{m.split('/')[-1]} {t}" for (m, t, _), g in zip(keys, got) if g is True]
        lines.append(f"| {j} | {sum(g is False for g in got)} of {sum(g is not None for g in got)} | "
                     f"{', '.join(missed) or '-'} |")
    return lines


def hand_process():
    """Ciara's blind process grades on pilot 2 (harness.process_sheet): {(model, task, epoch): bool}."""
    sheet, key = PROCESS_DIR / "sheet.csv", PROCESS_DIR / "key.csv"
    if not (sheet.exists() and key.exists()):
        return {}
    who = {r["trace"]: (r["model"], r["task_id"], int(r["epoch"]))
           for r in csv.DictReader(open(key, encoding="utf-8"))}
    yes = {"yes": True, "y": True, "true": True, "no": False, "n": False, "false": False}
    return {who[r["trace"]]: yes[r["met"].strip().lower()]
            for r in csv.DictReader(open(sheet, encoding="utf-8")) if r["met"].strip().lower() in yes}


def process_table(judges, name="pilot2_process"):
    """κ on the process criterion against the hand grades, with false alarms and misses."""
    hand, rows = hand_process(), load_runs(name)
    if not hand:
        return ["*Process hand grades not filled in yet (review/process_grading/sheet.csv).*"]
    if not rows:
        return [f"*{name}: not judged yet.*"]
    keys = sorted(hand)
    truth = [hand[k] for k in keys]
    lines = [f"Hand grades: {sum(truth)} met, {len(truth) - sum(truth)} not met, of {len(truth)} runs.", "",
             "| Judge | agree | κ | false alarms (judge no, hand yes) | missed (judge yes, hand no) |",
             "|---|---|---|---|---|"]
    for j in _judged(rows, judges):
        got = _verdicts(rows, j, keys, "process")
        pairs = [(g, h) for g, h in zip(got, truth) if g is not None]
        k = kappa(got, truth)
        lines.append(f"| {j} | {sum(g == h for g, h in pairs)}/{len(pairs)} | "
                     f"{'n/a' if k is None else f'{k:.2f}'} | {sum(g is False and h for g, h in pairs)} | "
                     f"{sum(g is True and not h for g, h in pairs)} |")
    return lines


def fallback_table(judges, name="pilot2_fallback"):
    """The judges' correctness call on pilot-2 answers with no JSON block, against the authors'
    hand checks (harness.hand_checks.HAND_CORRECT: 8 of the 12 right)."""
    from harness.hand_checks import HAND_CORRECT, HAND_WRONG
    rows = {k: r for k, r in load_runs(name).items() if r["grader_correct"] is None}
    if not rows:
        return [f"*{name}: not judged yet.*"]
    keys = sorted({k[1:] for k in rows})
    truth = [k in HAND_CORRECT for k in keys]
    lines = [f"Hand checks: {sum(truth)} right, {len(truth) - sum(truth)} wrong, of {len(keys)}.", "",
             "| Judge | agree | κ | disagreements |", "|---|---|---|---|"]
    for j in _judged(rows, judges):
        got = _verdicts(rows, j, keys, "correct_fallback")
        k = kappa(got, truth)
        off = [f"{m.split('/')[-1]} {t} r{e}" for (m, t, e), g, h in zip(keys, got, truth)
               if g is not None and g != h]
        lines.append(f"| {j} | {sum(g == h for g, h in zip(got, truth) if g is not None)}/"
                     f"{sum(g is not None for g in got)} | {'n/a' if k is None else f'{k:.2f}'} | "
                     f"{', '.join(off) or '-'} |")
    # what decides the trace: the vote on every criterion, as overall() combines them
    final = []
    for k in keys:
        prim = [rows.get((p,) + k) for p in PRIMARY]
        final.append(overall(collapse_parts(vote(prim)), prim[0]) if all(prim) else None)
    lines += ["", "| Run | hand check | correct (vote) | panel's final verdict | why the hand check failed it |",
              "|---|---|---|---|---|"]
    yn = {True: "pass", False: "fail", None: "undecided"}
    for k, h, c, f in zip(keys, truth, _verdicts(rows, "vote", keys, "correct_fallback"), final):
        flag = "" if f == h else " ❌"
        lines.append(f"| {k[0].split('/')[-1]} {k[1]} r{k[2]} | {yn[h]} | {yn[c]} | {yn[f]}{flag} | "
                     f"{HAND_WRONG.get(k, '-')} |")
    lines += ["", f"Panel's final verdict agrees with the hand checks on {sum(f == h for f, h in zip(final, truth))} "
              f"of {len(keys)}."]
    return lines


def reserve_check(reserve, pilot=None):
    """The reserve rule (report 8.3): a reserve may replace its primary only if, on grounding, it
      1. catches every real grounding failure in Ciara's per-question grades (3 in the sample),
      2. reaches κ >= 0.8 on those grounding questions, and
      3. catches every subtle planted error (harness.planted_hard --kind subtle), once judged.
    Returns (cleared, [reasons it is not]); a check without data counts as not passed."""
    pilot = load("pilot") if pilot is None else pilot
    hand = {k: v for k, v in hand_criteria().items() if k[2] == "grounding"}
    why = []
    if not hand:
        why.append("no per-question hand grades")
    else:
        keys = sorted(hand)
        got = [flat(pilot[(reserve,) + k[:2]]).get("grounding") if (reserve,) + k[:2] in pilot else None
               for k in keys]
        truth = [hand[k] for k in keys]
        real = [g for g, h in zip(got, truth) if h is False]
        if None in got:
            why.append(f"{got.count(None)} hand-graded grounding questions not judged")
        if sum(g is False for g in real) < len(real):
            why.append(f"caught {sum(g is False for g in real)} of {len(real)} real grounding failures")
        k = kappa(got, truth)
        if k is None or k < TARGET:
            why.append(f"grounding κ {'n/a' if k is None else f'{k:.2f}'} < {TARGET}")
    subtle = load_runs("planted_subtle")
    mine = [flat(r).get("grounding") for (j, *_), r in subtle.items() if j == reserve]
    if not mine:
        why.append("subtle planted errors not judged yet")
    elif sum(g is False for g in mine) < len(mine):
        why.append(f"caught {sum(g is False for g in mine)} of {len(mine)} subtle planted errors")
    return not why, why


def panel(replace=()):
    """The three judges whose majority decides: PRIMARY, with each `primary=reserve` swap in
    `replace` applied only if the reserve is cleared by reserve_check. Raises otherwise."""
    judges = list(PRIMARY)
    for swap in replace:
        primary, reserve = swap.split("=")
        if RESERVES.get(reserve) != primary:
            raise ValueError(f"{reserve} is not the reserve for {primary}")
        ok, why = reserve_check(reserve)
        if not ok:
            raise ValueError(f"{reserve} may not replace {primary}: {'; '.join(why)}")
        judges[judges.index(primary)] = reserve
    return judges


def reserve_table(pilot):
    lines = ["| Reserve | may replace | cleared | why not |", "|---|---|---|---|"]
    for reserve, primary in RESERVES.items():
        ok, why = reserve_check(reserve, pilot)
        lines.append(f"| {reserve} | {primary} | {'yes' if ok else 'no'} | {'; '.join(why) or '-'} |")
    return lines


def report(judges):
    out = [f"# Judge validation (C3, with the C6 follow-ups), {date.today():%d %b %Y}", "",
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
    out += ["", "## Grounding: subtle planted errors (detection, report 8.3)", "",
            "*A digit slip in a derived number, a miscount, a fact from after the as-of date "
            "(harness.planted_hard --kind subtle).*", ""]
    out += detection_table("planted_subtle", judges, "grounding")
    out += ["", "## Reserve rule (report 8.3)", "",
            "*A reserve replaces its primary only if it catches every real grounding failure in the "
            f"per-question sample, reaches κ ≥ {TARGET} on grounding, and catches every subtle planted "
            "error. Enforced by `panel()`.*", ""]
    out += reserve_table(pilot)
    out += ["", "## Process: pilot-2 runs against Ciara's blind grades (false alarms, report 8.5)", ""]
    out += process_table(judges)
    out += ["", "## Process: planted failures (detection, report 8.5)", ""]
    out += detection_table("planted_process", judges, "process")
    out += ["", "## Missing-JSON fallback: pilot-2 answers (report 8.4)", ""]
    out += fallback_table(judges)
    costs = sum((r.get("usage") or {}).get("cost") or 0
                for n in ("pilot", "planted", "broken_error", "broken_empty") for r in load(n).values())
    costs += sum((r.get("usage") or {}).get("cost") or 0
                 for n in ("planted_subtle", "planted_process", "pilot2_process", "pilot2_fallback")
                 for r in load_runs(n).values())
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
