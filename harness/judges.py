"""LLM judges (C3): grade what the deterministic grader can't, on finished traces.

    python -m harness.judges logs/pilot --judges gemini --limit 3 --dry-run   # prompts, no calls
    python -m harness.judges logs/pilot --judges gemini,kimi,qwen             # real run

Panel and rules: review/judge_proposal_2026-11-02.md. Each judge answers yes/no questions with a
one-line quote as evidence:
  grounding         every number the answer gives as data comes from a tool result (all answers)
  process           the task's own judge criterion from harness/specs.py (7 tasks)
  rubric_<n>        each rubric criterion in the task file, with its points (4 tasks); a criterion
                    with several `parts` is asked one part at a time (rubric_<n>a, rubric_<n>b, ...)
                    and earns its points only if every part is met (report section 8.2)
  correct_fallback  is the answer right, when it has no JSON block for the grader (J4)
Runs cut off at the message limit have no final answer, so they are not judged.

Calls go to OpenRouter (OPENROUTER_API_KEY, from .env or the environment) at temperature 0.
Every call is appended to review/judges/<out>.jsonl with the parsed verdicts, the model version
OpenRouter reports and the cost, so a run can be stopped and resumed without paying twice.
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from harness.grading import grade, load_task
from harness.report import latest_logs
from harness.specs import SPECS

REPO = Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "review" / "judges"
OPENROUTER_URL = "https://openrouter.ai/api/v1"

# Dated versions from OpenRouter's model list, 7 Nov 2026. The version actually served is
# recorded with every call ("served_model").
JUDGES = {
    "gemini": "google/gemini-4-argon",
    "kimi": "moonshotai/kimi-k3.1-pro",
    "qwen": "qwen/qwen3.8-max-0902",
    # reserves, checked on the pilot traces so a judge below target can be swapped at once
    "gemini-reserve": "google/gemini-3.8-flash",
    "kimi-reserve": "moonshotai/kimi-k3",
    "qwen-reserve": "qwen/qwen3.8-flash",
}
MAX_TOOL_RESULT = 64 * 1024   # what the agent itself was shown of one result in the pilot

GROUNDING = ("Every number the final answer gives as data (a price, rate, return, amount, count or "
             "ratio taken from or computed from data) appears in the tool results above, or follows "
             "from them by arithmetic the answer describes or that is evident. Ignore dates, numbers "
             "that only restate the question or its definition, and numbers in a refusal that says "
             "the data is missing. Matching the gold answer is NOT evidence: a number is grounded "
             "only if the tool results support it. If the answer gives no data numbers at all, "
             "this is met. If any "
             "data number cannot be traced to a tool result, it is NOT met: quote that number.")
FALLBACK = ("The answer is correct: judged against the gold answer and pass rule above, and within "
            "the tolerance, it gives the right result (or rightly declines, if the gold says the "
            "data can't answer). Judge only correctness, not format.")

SYSTEM = """You are grading one answer from an AI research assistant that used financial data tools.
You see the question, how it is graded, the gold answer, every tool call with its result, and the
final answer. Answer each numbered criterion with met true or false, and quote one short line from
the answer or the trace as evidence. Judge only what each criterion asks. Do not reward effort or
length. Reply with one JSON object and nothing else:
{"<criterion id>": {"met": true or false, "evidence": "<short quote>"}, ...}"""


def load_env(path=REPO / ".env"):
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def criteria(task_id, result):
    """The yes/no questions for one answer: [(id, text, points or None)]."""
    task, spec = load_task(task_id), SPECS[task_id]
    out = [("grounding", GROUNDING, None)]
    judge = spec.get("judge") or ""
    if judge and not judge.startswith("rubric:"):
        out.append(("process", f"The answer {judge}.", None))
    for i, item in enumerate(task.get("rubric") or [], 1):
        parts = item.get("parts") or []
        if not parts:
            out.append((f"rubric_{i}", item["criterion"], item["points"]))
        for letter, part in zip("abcdefgh", parts):
            out.append((f"rubric_{i}{letter}",
                        f"{part} [part {letter} of criterion {i}: {item['criterion']}]", item["points"]))
    if result["correctness_by"] != "grader":
        out.append(("correct_fallback", FALLBACK, None))
    return out


def _content(m):
    return m.text if m.text else str(m.content)


def render_trace(messages, answer=""):
    """Tool calls with their results, in order (the system prompt, question and final answer are
    shown apart, so the final answer's text is left out here)."""
    lines = []
    for m in messages:
        if m.role == "assistant":
            if m.text and m.text.strip() and m.text.strip() != (answer or "").strip():
                lines.append(f"[assistant] {m.text.strip()}")
            for tc in m.tool_calls or []:
                lines.append(f"[call] {tc.function}({json.dumps(tc.arguments, default=str)})")
        elif m.role == "tool":
            body = _content(m)
            if len(body) > MAX_TOOL_RESULT:
                body = body[:MAX_TOOL_RESULT] + " …[cut here, as for the agent]"
            lines.append(f"[result of {m.function}] {body}")
    return "\n".join(lines)


def build_prompt(task_id, messages, answer, items):
    task = load_task(task_id)
    crit = "\n".join(f"{cid}: {text}" + (f" ({pts:+d} points)" if pts is not None
                                          and not PART.fullmatch(cid) else "")
                     for cid, text, pts in items)
    return (f"QUESTION (as of {task['as_of']}):\n{task['query']}\n\n"
            f"DEFINITION: {task.get('definition') or 'none'}\n"
            f"PASS RULE: {json.dumps(task.get('pass_rule'))}\n"
            f"TOLERANCE: {json.dumps(task.get('tolerance'))}\n"
            f"GOLD ANSWER: {json.dumps(task['gold'])}\n\n"
            f"TRACE:\n{render_trace(messages, answer)}\n\n"
            f"FINAL ANSWER:\n{answer}\n\n"
            f"CRITERIA (answer every id):\n{crit}")


def parse_verdicts(text, ids):
    """{id: {"met": bool, "evidence": str}} for every expected id; missing or unreadable -> None."""
    text = (text or "").strip()
    m = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        obj = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        obj = {}
    out = {}
    for cid in ids:
        v = obj.get(cid)
        met = v.get("met") if isinstance(v, dict) else None
        if isinstance(met, str):
            met = {"true": True, "false": False}.get(met.strip().lower())
        out[cid] = {"met": met if isinstance(met, bool) else None,
                    "evidence": str(v.get("evidence", ""))[:500] if isinstance(v, dict) else ""}
    return out


PART = re.compile(r"rubric_(\d+)([a-h])")


def collapse_parts(met):
    """{criterion: met} with each split rubric criterion (rubric_3a, rubric_3b, ...) also given as
    one criterion (rubric_3): met only if every part is met, not met if any part is not, else None."""
    groups = {}
    for cid, m in met.items():
        hit = PART.fullmatch(cid)
        if hit:
            groups.setdefault(f"rubric_{hit.group(1)}", []).append(m)
    out = dict(met)
    for cid, ms in groups.items():
        out[cid] = False if False in ms else None if None in ms else True
    return out


def rubric_score(verdicts, items):
    """Points for the rubric criteria met (negative criteria subtract), or None without a rubric.
    A criterion split into parts counts once, and only if every part is met."""
    points = {}
    for cid, _, pts in items:
        if pts is not None:
            hit = PART.fullmatch(cid)
            points[f"rubric_{hit.group(1)}" if hit else cid] = pts
    if not points:
        return None
    met = collapse_parts({c: (v or {}).get("met") for c, v in verdicts.items()})
    return sum(pts for cid, pts in points.items() if met.get(cid))


def cases(source):
    """One case per finished trace: (model, task_id, epoch, messages, answer, grade result).
    `source` is a log folder, or a planted-cases file from harness.planted (trace from its log, new
    answer). `epoch` is the run number (1-3 in pilot 2; always 1 in the first pilot), so the three
    runs of a task are judged and resumed separately."""
    if str(source).endswith(".json"):
        from inspect_ai.log import read_eval_log
        logs = {}
        for c in json.loads(Path(source).read_text(encoding="utf-8")):
            log = logs.setdefault(c["log"], read_eval_log(c["log"]))
            epoch = c.get("epoch", 1)
            s = next(x for x in log.samples if x.id == c["task_id"] and (x.epoch or 1) == epoch)
            yield (c["model"], c["task_id"], epoch, s.messages, c["answer"],
                   grade(c["task_id"], c["answer"]))
        return
    for model, log in sorted(latest_logs(source).items()):
        for s in sorted(log.samples, key=lambda s: (s.id, s.epoch or 1)):
            if s.limit:            # cut off at the message limit: no final answer to judge
                continue
            answer = s.output.completion if s.output else ""
            if not answer.strip():
                continue
            yield (model.removeprefix("openrouter/"), s.id, s.epoch or 1, s.messages, answer,
                   grade(s.id, answer))


def call_judge(client, model, prompt, retries=3):
    for attempt in range(retries):
        try:
            r = client.chat.completions.create(
                model=model, temperature=0, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                extra_body={"usage": {"include": True}})
            usage = r.usage.model_dump() if r.usage else {}
            return r.choices[0].message.content, r.model, usage
        except Exception as e:   # rate limits and timeouts: back off, then record the failure
            if attempt == retries - 1:
                return None, None, {"error": f"{type(e).__name__}: {e}"[:500]}
            time.sleep(5 * 2 ** attempt)


def done_keys(path):
    keys = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("raw") is not None:
                keys.add((r["judge"], r["model"], r["task_id"], r.get("epoch", 1)))
    return keys


SHEET = REPO / "review" / "criteria_grading" / "sheet.csv"


def blind_grades_saved(sheet=SHEET, repo=REPO):
    """C1 rule: the human answers are saved before any judge output exists. True only when every
    question on the per-question sheet has a yes/no in `met` and the sheet is committed as it is
    (no uncommitted edits), so the commit time shows the grades came first. Returns (ok, reason)."""
    import csv
    import subprocess
    if not sheet.exists():
        return False, f"{sheet} is missing"
    rows = list(csv.DictReader(open(sheet, encoding="utf-8")))
    blank = [f"{r['trace']}/{r['criterion']}" for r in rows if not r["met"].strip()]
    if blank:
        return False, f"{len(blank)} of {len(rows)} questions have no grade yet (e.g. {blank[:3]})"
    rel = sheet.relative_to(repo).as_posix()
    git = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True)
    if git("ls-files", "--error-unmatch", rel).returncode != 0:
        return False, f"{rel} is not committed"
    if git("diff", "--quiet", "HEAD", "--", rel).returncode != 0:
        return False, f"{rel} has uncommitted changes; commit the grades first"
    return True, "grades filled in and committed"


def spent_so_far(out_dir=OUT_DIR):
    """Judge spend already recorded in every review/judges/*.jsonl, in USD."""
    total = 0.0
    for path in out_dir.glob("*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                total += (json.loads(line).get("usage") or {}).get("cost") or 0
    return total


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("log_dir")
    p.add_argument("--judges", default="gemini,kimi,qwen", help=f"any of {list(JUDGES)}")
    p.add_argument("--out", help="output name in review/judges/ (default: the log folder's name)")
    p.add_argument("--tasks", help="comma-separated task ids (default: all)")
    p.add_argument("--limit", type=int, help="judge only the first N traces")
    p.add_argument("--only-fallback", action="store_true",
                   help="judge only answers with no JSON block (the missing-JSON fallback test, 8.4)")
    p.add_argument("--dry-run", action="store_true", help="print prompts and sizes; call nothing")
    p.add_argument("--max-cost", type=float,
                   help="stop before the next call once the spend recorded in review/judges/*.jsonl "
                        "plus this session reaches this many USD")
    p.add_argument("--skip-blind-check", action="store_true",
                   help="run even if the C1 per-question hand grades aren't filled in and committed "
                        "(only for judging runs after validation)")
    p.add_argument("--hand-sheet", default=SHEET.relative_to(REPO).as_posix(),
                   help="the blind hand-grade sheet that must be filled in and committed first "
                        "(default: the C1 sheet; review/process_grading/sheet.csv for the pilot-2 "
                        "process check)")
    a = p.parse_args(argv)

    judges = a.judges.split(",")
    unknown = [j for j in judges if j not in JUDGES]
    if unknown:
        p.error(f"unknown judge(s) {unknown}; choose from {list(JUDGES)}")
    todo = list(cases(a.log_dir))
    if a.tasks:
        todo = [c for c in todo if c[1] in set(a.tasks.split(","))]
    if a.only_fallback:
        todo = [c for c in todo if c[5]["correctness_by"] != "grader"]
    todo = todo[:a.limit] if a.limit else todo
    out = OUT_DIR / f"{a.out or Path(a.log_dir).stem}.jsonl"

    if a.dry_run:
        chars = 0
        for model, task_id, epoch, messages, answer, result in todo:
            items = criteria(task_id, result)
            prompt = build_prompt(task_id, messages, answer, items)
            chars += len(prompt) + len(SYSTEM)
            print(f"{model:28s} {task_id:16s} run {epoch} ~{(len(prompt) + len(SYSTEM)) // 4:6d} tokens  "
                  f"{[cid for cid, _, _ in items]}")
        print(f"\n{len(todo)} traces x {len(judges)} judges = {len(todo) * len(judges)} calls, "
              f"~{chars // 4 * len(judges):,} input tokens in all. Nothing was sent.")
        if todo:
            model, task_id, _, messages, answer, result = todo[0]
            print(f"\n--- prompt for {model} / {task_id} ---\n{SYSTEM}\n\n"
                  f"{build_prompt(task_id, messages, answer, criteria(task_id, result))[:6000]}")
        return

    if not a.skip_blind_check:
        ok, why = blind_grades_saved(REPO / a.hand_sheet)
        if not ok:
            sys.exit(f"Not running judges: C1 hand grades come first. {why}.")
    load_env()
    if not os.environ.get("OPENROUTER_API_KEY"):
        sys.exit("OPENROUTER_API_KEY is not set (put it in .env). Use --dry-run to check prompts.")
    from openai import OpenAI
    client = OpenAI(base_url=OPENROUTER_URL, api_key=os.environ["OPENROUTER_API_KEY"])
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    skip = done_keys(out)
    spent, before = 0.0, spent_so_far()
    stopped = False
    for judge in judges:
        for model, task_id, epoch, messages, answer, result in todo:
            if (judge, model, task_id, epoch) in skip:
                continue
            if a.max_cost is not None and before + spent >= a.max_cost:
                stopped = True
                break
            items = criteria(task_id, result)
            raw, served, usage = call_judge(client, JUDGES[judge],
                                            build_prompt(task_id, messages, answer, items))
            verdicts = parse_verdicts(raw, [cid for cid, _, _ in items])
            row = {"judge": judge, "requested_model": JUDGES[judge], "served_model": served,
                   "model": model, "task_id": task_id, "epoch": epoch,
                   "grader_correct": result["correct"],
                   "format": result["format"], "verdicts": verdicts,
                   "rubric_score": rubric_score(verdicts, items), "usage": usage, "raw": raw}
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            spent += usage.get("cost") or 0
            unread = [c for c, v in verdicts.items() if v["met"] is None]
            print(f"{judge:15s} {model:28s} {task_id:16s} r{epoch} "
                  + ("FAILED " + usage.get("error", "") if raw is None else
                     " ".join(f"{c}={'Y' if v['met'] else 'N' if v['met'] is False else '?'}"
                              for c, v in verdicts.items()))
                  + (f"  (unreadable: {unread})" if raw is not None and unread else ""))
        if stopped:
            break
    if stopped:
        print(f"\nSTOPPED at the ${a.max_cost:.2f} cap: ${before + spent:.2f} recorded in all. "
              f"Rerun the same command with a higher --max-cost to resume.")
    print(f"\nWrote {out}. Cost this session: ${spent:.2f}; all judge runs so far: ${before + spent:.2f}")


if __name__ == "__main__":
    main()
