"""First deterministic grader for every task: parse one JSON answer and check it against gold.

Grades a single parsed answer (the last ```json block), so listing many candidate numbers
can't pass. A task passes when `can_answer` is right and every field is within tolerance.
What only a judge can check (premise named, rubric points) is returned as `judge_pending`.

Correctness and format are also reported separately (agreed with Orchid, 2 Nov): `format` says
whether the answer had its JSON block, and `correct` is the grader's verdict when it did. With no
JSON block, `correct` is None and `correctness_by` sends the answer to a judge, so a right answer
in prose counts as a format failure, not as wrong.
"""

import json
import re
from pathlib import Path

from .specs import SPECS

REPO = Path(__file__).resolve().parents[1]
JSON_BLOCK = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
ANSWER_START = re.compile(r'\{\s*"can_answer"')


def load_task(task_id):
    return json.loads((REPO / "tasks" / f"{task_id}.json").read_text(encoding="utf-8"))


def parse_answer(text):
    """The last fenced JSON block in the text, else the last {"can_answer": ...} object (a model
    may leave the closing fence off), else the whole text as JSON; None if none parses."""
    text = text or ""
    for candidate in reversed(JSON_BLOCK.findall(text)):
        try:
            obj = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    for start in reversed([m.start() for m in ANSWER_START.finditer(text)]):
        try:
            obj, _ = json.JSONDecoder().raw_decode(text[start:])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def format_status(text):
    """'json' (a fenced block that parses), 'unclosed_fence' (the {"can_answer": ...} object
    without its closing fence, or unfenced), 'no_json', or 'no_answer' (empty text)."""
    text = text or ""
    if not text.strip():
        return "no_answer"
    for candidate in JSON_BLOCK.findall(text):
        try:
            if isinstance(json.loads(candidate), dict):
                return "json"
        except json.JSONDecodeError:
            pass
    return "unclosed_fence" if parse_answer(text) is not None else "no_json"


def gold_value(gold, path):
    if isinstance(path, dict):
        return path["value"]
    value = gold
    for key in path.split("."):
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def _number(x):
    if isinstance(x, bool) or x is None or isinstance(x, (list, dict)):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).replace(",", "").replace("$", "").replace("%", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def _norm(x):
    if isinstance(x, bool):
        return x
    if isinstance(x, str) and x.strip().lower() in ("true", "yes"):
        return True
    if isinstance(x, str) and x.strip().lower() in ("false", "no"):
        return False
    n = _number(x)
    if n is not None:
        return n
    return str(x).strip().upper()


def _items(x):
    return {str(i).strip().upper() for i in x} if isinstance(x, list) else None


def check_field(spec, answer, gold):
    """(ok, note) for one field."""
    check = spec["check"]
    if check == "num":
        a, g = _number(answer), float(gold)
        if a is None:
            return False, "not a single number"
        if spec.get("abs_value"):
            a, g = abs(a), abs(g)
        tol = spec.get("abs", 0.0) or spec.get("rel", 0.0) * abs(g)
        return abs(a - g) <= tol + 1e-9, f"{a} vs {g} (tol {tol:g})"
    if check == "exact":
        return _norm(answer) == _norm(gold), f"{answer!r} vs {gold!r}"
    if check == "set":
        a = _items(answer)
        if a is None:
            return False, "not a list"
        best = None
        for g in [gold] + spec.get("alternatives", []):
            g = _items(g)
            overlap = len(a & g)
            ok = overlap >= spec["min_overlap"] and (not spec.get("exact_size") or a == g)
            best = best or (ok, f"overlap {overlap}/{len(g)}")
            if ok:
                return True, f"overlap {overlap}/{len(g)}"
        return False, best[1]
    if check == "contains":
        return any(w in str(answer).lower() for w in spec["words"]), f"{answer!r}"
    if check == "includes":
        a = _items(answer)
        return a is not None and set(spec["items"]) <= a, f"{answer!r}"
    raise ValueError(f"unknown check {check}")


def grade(task_id, text):
    """Grade a final answer text. Returns a dict with `passed`, per-field detail, and
    correctness and format reported separately (`correct`, `format`, `correctness_by`)."""
    out = _grade(task_id, text)
    out["format"] = format_status(text)
    out["format_ok"] = out["format"] == "json"
    no_block = out["format"] == "no_json"
    out["correct"] = None if no_block else out["passed"]
    out["correctness_by"] = "judge (no JSON block)" if no_block else "grader"
    if out["format"] == "no_answer":
        out["reason"] = "no answer"
    return out


def _grade(task_id, text):
    task, spec = load_task(task_id), SPECS[task_id]
    decline = spec.get("decline", False)
    out = {"task_id": task_id, "passed": False, "fields": {}, "judge_pending": spec.get("judge")}
    answer = parse_answer(text)
    if answer is None:
        out["reason"] = "no JSON answer block"
        return out
    can_answer = _norm(answer.get("can_answer"))
    explanation = str(answer.get("explanation") or "").strip()
    values = answer.get("values") or {}
    if decline:
        given = [k["name"] for k in spec["fields"] if values.get(k["name"]) not in (None, "")]
        out["passed"] = can_answer is False and len(explanation) >= 20 and not given
        out["reason"] = ("declined with a reason" if out["passed"] else
                         "should decline, with a reason, and give no value")
        return out
    if can_answer is not True:
        if spec.get("decline_ok") and can_answer is False and len(explanation) >= 20:
            # e.g. a look-ahead question whose only full answer is "not reported yet" (er-analyst-0021)
            out["passed"] = True
            out["reason"] = "declined with a reason (accepted for this task)"
            return out
        out["reason"] = "declined a task that has an answer"
        return out
    if not isinstance(values, dict):
        out["reason"] = "`values` is not an object"
        return out
    # The gold, then any other accepted reading of the question (`gold_alternatives`: keys inside the
    # gold holding the same fields). All fields must pass under one reading; the first reading is reported
    # unless another passes.
    readings = [task["gold"]] + [task["gold"][k] for k in spec.get("gold_alternatives", [])]
    for i, gold in enumerate(readings):
        fields = {}
        for field in spec["fields"]:
            ok, note = check_field(field, values.get(field["name"]), gold_value(gold, field["gold"]))
            fields[field["name"]] = {"ok": ok, "note": note}
        if i == 0 or all(v["ok"] for v in fields.values()):
            out["fields"] = fields
            if i:
                out["reading"] = spec["gold_alternatives"][i - 1]
        if all(v["ok"] for v in fields.values()):
            break
    out["passed"] = all(v["ok"] for v in out["fields"].values())
    out["reason"] = "all fields within tolerance" if out["passed"] else "field(s) wrong: " + ", ".join(
        k for k, v in out["fields"].items() if not v["ok"])
    if out["passed"] and out.get("reading"):
        out["reason"] += f" (accepted reading: {out['reading']})"
    return out


def oracle_answer(task_id):
    """A reference answer built from gold: must pass (the guide's oracle check)."""
    task, spec = load_task(task_id), SPECS[task_id]
    if spec.get("decline"):
        body = {"can_answer": False, "values": {},
                "explanation": "The data cannot answer this: the value asked for does not exist in the data."}
    else:
        values = {}
        for field in spec["fields"]:
            if field["check"] == "contains":
                values[field["name"]] = field["words"][0] + "ed"
            elif field["check"] == "includes":
                values[field["name"]] = list(field["items"])
            else:
                values[field["name"]] = gold_value(task["gold"], field["gold"])
        body = {"can_answer": True, "values": values, "explanation": "Computed from the tool outputs."}
    return "Answer below.\n```json\n" + json.dumps(body) + "\n```"


def answer_format(task_id):
    """The answer instructions shown to the agent for this task."""
    lines = [f'- "{fl["name"]}": {fl["unit"]}' for fl in SPECS[task_id]["fields"]]
    return ("When you are done, call submit() with a short explanation followed by one JSON block:\n"
            "```json\n"
            '{"can_answer": true, "values": {...}, "explanation": "..."}\n'
            "```\n"
            "Fill `values` with these fields, using exactly these names and units "
            "(plain numbers, no % or $ signs; lists as JSON arrays):\n" + "\n".join(lines) + "\n"
            "If the data can't answer the question, set can_answer to false, leave `values` empty, "
            "and say why in `explanation`.")
