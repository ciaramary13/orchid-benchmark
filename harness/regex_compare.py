"""J8: our JSON grader vs a regex-style grader that reads numbers straight from the answer text.

The regex grader passes a field if any number (or ticker, or keyword) in the final answer text
matches the gold within the same tolerance; no JSON needed. Compared on the pilot answers and on
the guide's negative checks (empty, refusal, "list every number").

    python -m harness.regex_compare logs/pilot
"""

import json
import re
import sys

from inspect_ai.log import list_eval_logs, read_eval_log

from harness.dry_run import spray
from harness.grading import check_field, gold_value, grade, load_task, oracle_answer
from harness.specs import SPECS

NUMBER = re.compile(r"[-−]?\$?\d[\d,]*(?:\.\d+)?")
DECLINE = re.compile(r"not available|cannot|can't|no (?:data|price|return)|unable|does not exist|"
                     r"isn't available|not yet|after the (?:data|snapshot)", re.I)


def numbers_in(text):
    out = []
    for m in NUMBER.findall(text):
        try:
            out.append(float(m.replace("−", "-").replace("$", "").replace(",", "")))
        except ValueError:
            pass
    return out


def regex_grade(task_id, text):
    """Pass if every field is found somewhere in the text (decline tasks: a refusal phrase)."""
    spec, task = SPECS[task_id], load_task(task_id)
    if spec.get("decline"):
        return bool(DECLINE.search(text or ""))
    nums, upper = numbers_in(text or ""), set(re.findall(r"\b[A-Z]{1,5}\b", text or ""))
    for field in spec["fields"]:
        gold = gold_value(task["gold"], field["gold"])
        kind = field["check"]
        if kind == "num":
            if not any(check_field(field, n, gold)[0] for n in nums):
                return False
        elif kind == "set":
            if len(upper & {str(g).upper() for g in gold}) < field["min_overlap"]:
                return False
        elif kind == "exact":
            if str(gold).lower() not in (text or "").lower() and not (
                    isinstance(gold, bool) and (("not" in text.lower()) != gold)):
                return False
        elif kind == "contains":
            if not any(w in (text or "").lower() for w in field["words"]):
                return False
        elif kind == "includes":
            if not all(i in (text or "") for i in field["items"]):
                return False
    return True


def main(log_dir="logs/pilot"):
    agree = differ = 0
    rows = []
    for info in sorted(list_eval_logs(log_dir), key=lambda i: i.name):
        log = read_eval_log(info.name)
        for s in log.samples:
            text = s.output.completion
            j, r = grade(s.id, text)["passed"], regex_grade(s.id, text)
            agree += j == r
            if j != r:
                differ += 1
                rows.append((log.eval.model.split("/")[-1], s.id, "json pass" if j else "json fail",
                             "regex pass" if r else "regex fail"))
    print(f"pilot answers: JSON and regex graders agree on {agree} of {agree + differ}")
    for row in rows:
        print("  differs:", *row)
    neg = {"empty": lambda t: "", "refusal": lambda t: "I can't answer that.",
           "list every number": lambda t: spray(t)}
    for name, make in neg.items():
        passed = [t for t in SPECS if regex_grade(t, make(t)) and not SPECS[t].get("decline")]
        print(f"negative check '{name}': regex grader wrongly passes {len(passed)} non-decline tasks"
              + (f" (e.g. {passed[:3]})" if passed else ""))
    oracle = sum(regex_grade(t, oracle_answer(t)) for t in SPECS)
    print(f"oracle check: regex grader passes {oracle} of {len(SPECS)} reference answers")


if __name__ == "__main__":
    main(*sys.argv[1:])
