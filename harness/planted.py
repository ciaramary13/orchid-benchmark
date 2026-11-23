"""Planted answers for the grounding check (C3): numbers that no tool returned.

    python -m harness.planted logs/pilot          # writes review/judges/planted_cases.json

The broken-tool runs contain no invented numbers, so they only show whether a grounding judge
raises false alarms. To show it catches invented numbers, take correct, finished pilot answers
and change the headline number (the task's first numeric field) wherever the answer states it,
in the prose and the JSON block, to a believable value (a few percent off) that appears nowhere
in the trace. Every planted answer must be flagged; the untouched originals are the controls.

Judge them with: python -m harness.judges review/judges/planted_cases.json --out planted
"""

import json
import re
import sys
from pathlib import Path

from harness.grading import grade, parse_answer
from harness.report import latest_logs
from harness.specs import SPECS

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "review" / "judges" / "planted_cases.json"
# a number as written in prose or JSON: "198270", "198,270" (commas only in thousands groups, so
# a JSON separator isn't swallowed), "-37.63"; units may follow ("$198,270M", "6.9%"), but not
# inside words ("FY2022")
NUMBER = re.compile(r"(?<![\w.])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?![\d.])")
SHIFTS = (1.07, 0.94, 1.11, 0.91, 1.04)   # believable, but far outside every task's tolerance
N_CASES = 10


def _value(token):
    try:
        return float(token.replace(",", ""))
    except ValueError:
        return None


def _format_like(token, value):
    """`value` written the way `token` was: same decimals, thousands commas if it had them."""
    decimals = len(token.split(".")[1]) if "." in token else 0
    text = f"{value:,.{decimals}f}" if "," in token else f"{value:.{decimals}f}"
    return text


def _near(a, b, rel=0.002):
    return abs(a - b) <= rel * max(abs(a), abs(b), 1e-9)


def plant(answer, target, trace_numbers):
    """(new answer, planted value, n replaced), or None if no shift gives a value absent from the trace."""
    for shift in SHIFTS:
        planted = target * shift
        if any(_near(planted, n, 0.01) for n in trace_numbers):
            continue
        count = 0

        def swap(m):
            nonlocal count
            v = _value(m.group(0))
            if v is not None and _near(v, target):
                count += 1
                return _format_like(m.group(0), planted)
            return m.group(0)

        new = NUMBER.sub(swap, answer)
        if count:
            return new, round(planted, 6), count
    return None


def build(log_dir):
    cases, by_model = [], {}
    for model, log in sorted(latest_logs(log_dir).items()):
        for s in sorted(log.samples, key=lambda s: s.id):
            answer = s.output.completion if s.output else ""
            if s.limit or not grade(s.id, answer)["passed"]:
                continue
            num = [f for f in SPECS[s.id]["fields"] if f["check"] == "num"]
            values = (parse_answer(answer) or {}).get("values") or {}
            target = values.get(num[0]["name"]) if num else None
            if not isinstance(target, (int, float)) or isinstance(target, bool) or target == 0:
                continue
            trace = " ".join(str(m.content) for m in s.messages if m.role == "tool")
            trace_numbers = [v for v in map(_value, NUMBER.findall(trace)) if v is not None]
            done = plant(answer, float(target), trace_numbers)
            if done:
                new, planted, n = done
                by_model.setdefault(model, []).append({
                    "log": log.location, "model": model.removeprefix("openrouter/"), "task_id": s.id,
                    "field": num[0]["name"], "original_value": target, "planted_value": planted,
                    "replaced": n, "answer": new, "expected": {"grounding": False}})
    # alternate models so both are covered, one task each where possible
    seen = set()
    for i in range(max(map(len, by_model.values()), default=0)):
        for model in sorted(by_model):
            if i < len(by_model[model]) and len(cases) < N_CASES and by_model[model][i]["task_id"] not in seen:
                cases.append(by_model[model][i])
                seen.add(by_model[model][i]["task_id"])
    return cases


def main(log_dir="logs/pilot"):
    cases = build(log_dir)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(cases, indent=1), encoding="utf-8")
    for c in cases:
        print(f"{c['model']:28s} {c['task_id']:16s} {c['field']:24s} "
              f"{c['original_value']} -> {c['planted_value']} ({c['replaced']}x)")
    print(f"Wrote {OUT.relative_to(REPO)} ({len(cases)} planted answers).")


if __name__ == "__main__":
    main(*sys.argv[1:])
