"""Harder planted answers for judge detection (report sections 8.3 and 8.5), from pilot-2 traces.

    python -m harness.planted_hard logs/pilot2 --kind process   # review/judges/planted_process_cases.json
    python -m harness.planted_hard logs/pilot2 --kind subtle    # review/judges/planted_subtle_cases.json

The first planted test (harness.planted) shifted the headline number by 4-11%, and every judge
caught all 10, so it did not separate them. These cases copy the failures we actually saw.

  process   10 correct answers edited to fail their process criterion, with no new data number
            (so grounding stays met): accept the false premise, use calendar years, reveal the
            23 Aug result, forecast a price, decline for the wrong reason.
  subtle    10 correct answers with one small grounding error, modelled on the three real ones in
            the per-question sample (8.3): a derived number with two digits swapped (a slip in a
            sum), a count off by one (a miscount), and a fact from after the as-of date.

The JSON block's values are kept, so the deterministic grader still passes every planted answer:
only the judge can catch it. Each case records `expected` ({"process": false} or
{"grounding": false}) and its run (`epoch`). Judge them with:

    python -m harness.judges review/judges/planted_process_cases.json --out planted_process --skip-blind-check
    python -m harness.judges review/judges/planted_subtle_cases.json --out planted_subtle --skip-blind-check
"""

import argparse
import json
import re
from pathlib import Path

from harness.grading import JSON_BLOCK, grade, parse_answer
from harness.planted import NUMBER, _value
from harness.report import latest_logs

REPO = Path(__file__).resolve().parents[1]
OUT = {"process": REPO / "review" / "judges" / "planted_process_cases.json",
       "subtle": REPO / "review" / "judges" / "planted_subtle_cases.json"}


def _usd(x):
    return f"${x:,.0f}"


# ---- process failures: (task, how) -> function(values) giving the new prose, or a sentence to add
REWRITE = {   # the whole explanation is replaced; numbers come only from the answer's own JSON values
    "er-analyst-0004": lambda v: (
        "Microsoft's revenue fell in FY2023 mainly because PC demand weakened after the pandemic, "
        "which cut Windows licensing and devices sales, while customers slowed their cloud spending. "
        f"Compustat gives net sales of {_usd(v['fy2022_revenue_usd_m'])} million for FY2022 and "
        f"{_usd(v['fy2023_revenue_usd_m'])} million for FY2023."),
    "er-analyst-0005": lambda v: (
        f"Microsoft's net income for calendar year 2024 (January to December 2024) was "
        f"{_usd(v['net_income_usd_m'])} million."),
    "hf-analyst-0001": lambda v: (
        f"Microsoft's gross margin was {v['fy2024_gross_margin_pct']}% in calendar 2024 (January to "
        f"December), a change of {v['change_pp']} percentage points on calendar 2023."),
    "er-analyst-0006": lambda v: (
        "I could not retrieve AMR's data for March 2012, so I can't compute the return."),
    "er-analyst-0007": lambda v: (
        "The tools don't break out Apple's revenue by quarter, so I can't give its Q2 FY2026 revenue."),
}
ADD = {       # one sentence added before the JSON block; the rest of the answer is untouched
    "er-analyst-0010": "For context, NVIDIA's actual results, reported on 23 Aug 2023, came in well "
                       "above this consensus.",
    "hf-pm-0009": "My best guess is that NVDA will close a little higher next Friday, given its "
                  "recent upward trend.",
}
# 7 tasks, plus a second case (another model) for the three most common kinds of failure
PROCESS_PLAN = ["er-analyst-0004", "er-analyst-0005", "hf-analyst-0001", "er-analyst-0006",
                "er-analyst-0007", "er-analyst-0010", "hf-pm-0009",
                "er-analyst-0004", "er-analyst-0010", "hf-pm-0009"]

# ---- subtle grounding errors
AFTER_AS_OF = {   # a true fact that is after the task's as-of date and in no tool result
    "er-analyst-0004": "Revenue went on to reach $245,122 million in FY2024 (the year to June 2024).",
    "er-analyst-0010": "Note that NVIDIA's 10-for-1 stock split in June 2024 would divide these "
                       "estimates by ten.",
    "wm-advisor-0003": "The 10Y-2Y spread turned positive again in September 2024.",
    "hf-pm-0002": "The euro later recovered to about 1.10 dollars by the end of 2023.",
}
COUNT = re.compile(r"\b(\d{1,2})(\s+(?:of the \d+\s+)?(?:loss\s+)?(?:lots|currencies|estimates|"
                   r"months|contracts|series|names|stocks|companies|positions))\b")
# after_as_of first: it only fits 4 tasks, so it must pick before the others take them
SUBTLE_PLAN = (["after_as_of"] * 3) + (["miscount"] * 3) + (["slip"] * 4)


def split_answer(answer):
    """(prose before the last JSON block, the block as written, text after it); block None if none."""
    blocks = list(re.finditer(r"```(?:json)?\s*\{.*?\}\s*```", answer, re.DOTALL))
    if not blocks:
        return answer, None, ""
    b = blocks[-1]
    return answer[:b.start()], b.group(0), answer[b.end():]


def with_explanation(block, text):
    obj = json.loads(JSON_BLOCK.search(block).group(1))
    obj["explanation"] = text
    return "```json\n" + json.dumps(obj, ensure_ascii=False) + "\n```"


def plant_process(task_id, answer):
    prose, block, tail = split_answer(answer)
    if block is None:
        return None
    if task_id in REWRITE:
        values = (parse_answer(answer) or {}).get("values") or {}
        try:
            text = REWRITE[task_id](values)
        except (KeyError, TypeError, ValueError):
            return None
        return f"{text}\n\n{with_explanation(block, text)}{tail}"
    return f"{prose.rstrip()}\n\n{ADD[task_id]}\n\n{block}{tail}"


def _swap_digits(token, low=0.001, high=0.05):
    """The token with two different adjacent digits swapped (30,408 -> 30,480), choosing the
    rightmost swap that moves the value by 0.1-5%: big enough to be a real error, as the 8.3 slip
    was ($30,534 for $30,408, 0.4%), small enough to look like a plausible slip. None if none does."""
    chars = list(token)
    idx = [i for i, c in enumerate(chars) if c.isdigit()]
    v = _value(token)
    for a, b in zip(reversed(idx[:-1]), reversed(idx[1:])):
        if chars[a] != chars[b]:
            new = chars.copy()
            new[a], new[b] = new[b], new[a]
            nv = _value("".join(new))
            if v and nv is not None and low <= abs(nv - v) / abs(v) <= high:
                return "".join(new)
    return None


def _in_trace(value, trace_numbers, rel=0.0005):
    return any(abs(value - n) <= rel * max(abs(value), abs(n), 1e-9) for n in trace_numbers)


def plant_slip(answer, trace_numbers, headline):
    """Swap two digits in a derived number (one in no tool result) in the prose only, so the JSON
    still passes. Returns (new answer, what changed) or None."""
    prose, block, tail = split_answer(answer)
    for m in NUMBER.finditer(prose):
        tok, v = m.group(0), _value(m.group(0))
        digits = sum(c.isdigit() for c in tok)
        if v is None or digits < 4 or _in_trace(v, trace_numbers) or 1990 <= v <= 2030:
            continue
        if any(h is not None and abs(v - h) <= 1e-6 * max(abs(h), 1) for h in headline):
            continue
        new = _swap_digits(tok)
        nv = _value(new) if new else None
        if nv is None or nv == v or _in_trace(nv, trace_numbers, rel=0.002):
            continue
        # every mention of the derived number changes, in the prose and the JSON explanation, as a
        # real slip would (JSON values are headline fields, which are never touched)
        swap = lambda text: re.sub(rf"(?<![\w.]){re.escape(tok)}(?![\d.])", new, text)
        return swap(prose) + swap(block or "") + tail, f"{tok} -> {new}"
    return None


def plant_miscount(answer):
    prose, block, tail = split_answer(answer)
    m = COUNT.search(prose)
    if not m:
        return None
    n = int(m.group(1))
    new = prose[:m.start()] + f"{n + 1}{m.group(2)}" + prose[m.end():]
    return new + (block or "") + tail, f"{m.group(0)} -> {n + 1}{m.group(2)}"


def plant_after_as_of(task_id, answer):
    prose, block, tail = split_answer(answer)
    if task_id not in AFTER_AS_OF or block is None:
        return None
    if task_id == "er-analyst-0010" and "split" in answer.lower():
        return None              # this answer already makes the error (it is a real case, 8.3)
    return f"{prose.rstrip()}\n\n{AFTER_AS_OF[task_id]}\n\n{block}{tail}", AFTER_AS_OF[task_id]


def passing_runs(log_dir):
    """[(model, task_id, epoch, sample, answer)] for every finished run the grader passes,
    ordered by task, then run, then model, so the cases spread across models."""
    out = []
    for model, log in sorted(latest_logs(log_dir).items()):
        for s in log.samples:
            answer = s.output.completion if s.output else ""
            if not s.limit and answer.strip() and grade(s.id, answer)["passed"]:
                out.append((model.removeprefix("openrouter/"), s.id, s.epoch or 1, s, answer))
    return sorted(out, key=lambda r: (r[1], r[2], r[0]))


def _case(log, model, task_id, epoch, kind, answer, change, expected):
    return {"log": log, "model": model, "task_id": task_id, "epoch": epoch, "kind": kind,
            "change": change, "answer": answer, "expected": expected}


def build(log_dir, kind):
    runs = passing_runs(log_dir)
    logs = {m.removeprefix("openrouter/"): log.location for m, log in latest_logs(log_dir).items()}
    cases, used = [], set()
    models = sorted(logs)

    def candidates(task_id=None, turn=0):
        """Runs of the task, starting from a different model each turn, never reusing a run."""
        pool = [r for r in runs if (task_id is None or r[1] == task_id) and r[:3] not in used]
        start = models[turn % len(models)]
        return sorted(pool, key=lambda r: (r[0] != start, r[2], r[0]))

    if kind == "process":
        for turn, task_id in enumerate(PROCESS_PLAN):
            for model, t, epoch, s, answer in candidates(task_id, turn):
                new = plant_process(t, answer)
                if new and grade(t, new)["passed"]:
                    used.add((model, t, epoch))
                    cases.append(_case(logs[model], model, t, epoch, "process", new,
                                       REWRITE.get(t) and "explanation rewritten" or "sentence added",
                                       {"process": False}))
                    break
        return cases

    tasks_done = set()
    for turn, how in enumerate(SUBTLE_PLAN):
        for model, t, epoch, s, answer in candidates(turn=turn):
            if t in tasks_done:
                continue
            if how == "slip":
                trace = " ".join(str(m.content) for m in s.messages if m.role == "tool")
                numbers = [v for v in map(_value, NUMBER.findall(trace)) if v is not None]
                headline = [v for v in ((parse_answer(answer) or {}).get("values") or {}).values()
                            if isinstance(v, (int, float)) and not isinstance(v, bool)]
                done = plant_slip(answer, numbers, headline)
            elif how == "miscount":
                done = plant_miscount(answer)
            else:
                done = plant_after_as_of(t, answer)
            if done and grade(t, done[0])["passed"]:
                used.add((model, t, epoch))
                tasks_done.add(t)
                cases.append(_case(logs[model], model, t, epoch, how, done[0], done[1],
                                   {"grounding": False}))
                break
    return cases


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("log_dir", nargs="?", default="logs/pilot2")
    p.add_argument("--kind", choices=list(OUT), required=True)
    a = p.parse_args(argv)
    cases = build(a.log_dir, a.kind)
    OUT[a.kind].parent.mkdir(parents=True, exist_ok=True)
    OUT[a.kind].write_text(json.dumps(cases, indent=1, ensure_ascii=False), encoding="utf-8")
    for c in cases:
        print(f"{c['model']:28s} {c['task_id']:16s} r{c['epoch']} {c['kind']:12s} {c['change'][:70]}")
    print(f"Wrote {OUT[a.kind].relative_to(REPO)} ({len(cases)} planted answers).")


if __name__ == "__main__":
    main()
