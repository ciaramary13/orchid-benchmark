"""The judge script (C3), offline: questions per task, prompt, parsing and resuming. No API calls."""

import json
from types import SimpleNamespace as NS

from harness import judges
from harness.grading import grade, oracle_answer


def test_questions_per_task():
    ids = lambda t, text: [c for c, _, _ in judges.criteria(t, grade(t, text))]
    assert ids("er-analyst-0001", oracle_answer("er-analyst-0001")) == ["grounding"]
    assert ids("er-analyst-0004", oracle_answer("er-analyst-0004")) == ["grounding", "process"]
    rubric = ids("wm-advisor-0004", oracle_answer("wm-advisor-0004"))
    assert rubric[0] == "grounding" and rubric[1:] == [f"rubric_{i}" for i in range(1, len(rubric))]
    assert "process" not in rubric                      # "rubric: ..." specs are graded by the rubric
    # no JSON block: the judge also decides correctness (J4's fallback)
    assert ids("hf-quant-0001", "WTI settled at -37.63 USD.")[-1] == "correct_fallback"


def test_prompt_shows_tool_results_once_and_the_answer_once():
    answer = "Done.\n```json\n{\"can_answer\": true}\n```"
    msgs = [NS(role="assistant", text="", tool_calls=[NS(function="get_prices", arguments={"id": "1"})]),
            NS(role="tool", text="{'price': 250.42}", content="", function="get_prices"),
            NS(role="assistant", text=answer, tool_calls=None)]
    items = judges.criteria("er-analyst-0001", grade("er-analyst-0001", answer))
    prompt = judges.build_prompt("er-analyst-0001", msgs, answer, items)
    assert "[result of get_prices] {'price': 250.42}" in prompt
    assert prompt.count("Done.") == 1
    assert "Matching the gold answer is NOT evidence" in prompt


def test_parse_verdicts_is_forgiving_but_never_guesses():
    raw = 'Here you go: {"grounding": {"met": "false", "evidence": "-37.63 not in any result"}}'
    v = judges.parse_verdicts(raw, ["grounding", "process"])
    assert v["grounding"]["met"] is False and "-37.63" in v["grounding"]["evidence"]
    assert v["process"]["met"] is None                  # missing: unknown, not a pass or a fail
    assert judges.parse_verdicts("not json", ["grounding"])["grounding"]["met"] is None


def test_rubric_score_counts_negative_points():
    items = [("grounding", "", None), ("rubric_1", "", 3), ("rubric_2", "", 2), ("rubric_3", "", -2)]
    v = {"rubric_1": {"met": True}, "rubric_2": {"met": False}, "rubric_3": {"met": True}}
    assert judges.rubric_score(v, items) == 1
    assert judges.rubric_score(v, [("grounding", "", None)]) is None


def test_resume_skips_answered_calls_but_retries_failed_ones(tmp_path):
    path = tmp_path / "run.jsonl"
    rows = [{"judge": "gemini", "model": "m", "task_id": "t1", "raw": "{}"},
            {"judge": "gemini", "model": "m", "task_id": "t2", "raw": None}]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    assert judges.done_keys(path) == {("gemini", "m", "t1")}


# --- agreement (judge_agreement) and planted answers (planted) --------------------

from harness import judge_agreement as ja
from harness import planted


def test_kappa():
    assert ja.kappa([True, False, True, False], [True, False, True, False]) == 1
    assert ja.kappa([True, True, False, False], [True, False, True, False]) == 0
    assert ja.kappa([True, True], [True, True]) is None          # undefined, not "perfect"
    assert ja.kappa([True, None, False], [True, False, False]) == 1   # None is skipped


def test_vote_and_overall():
    row = lambda **met: {"verdicts": {c: {"met": m} for c, m in met.items()}}
    v = ja.vote([row(grounding=True, process=False), row(grounding=True, process=True),
                 row(grounding=False, process=None)])
    assert v == {"grounding": True, "process": None}   # process: 1-1 with one unreadable
    base = {"grader_correct": True, "rubric_score": None, "task_id": "er-analyst-0004"}
    assert ja.overall({"grounding": True, "process": True}, base) is True
    assert ja.overall({"grounding": False, "process": None}, base) is False   # any fail decides
    assert ja.overall({"grounding": True, "process": None}, base) is None
    fallback = {**base, "grader_correct": None}
    assert ja.overall({"grounding": True, "correct_fallback": True}, fallback) is True


def test_planting_keeps_the_json_and_changes_every_mention():
    answer = ('Revenue rose from $198,270M to $211,915M.\n```json\n{"can_answer": true, "values": '
              '{"fy2022_revenue_usd_m": 198270, "fy2023_revenue_usd_m": 211915}}\n```')
    new, value, n = planted.plant(answer, 198270.0, trace_numbers=[198270.0, 211915.0])
    assert n == 2 and "198,270" not in new and "198270" not in new and "211,915" in new
    assert grade("er-analyst-0004", new)["format"] == "json"
    assert not any(abs(value - t) / t < 0.01 for t in (198270.0, 211915.0))
    assert planted.plant("FY2022 was fine.", 2022.0, []) is None     # never edits inside words


def _git(repo, *args):
    import subprocess
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   cwd=repo, check=True, capture_output=True)


def test_blind_check_needs_every_grade_filled_and_committed(tmp_path):
    sheet = tmp_path / "sheet.csv"
    head = "trace,criterion,points,question,met,evidence\n"
    _git(tmp_path, "init", "-q")
    sheet.write_text(head + "T01,grounding,,q,yes,\nT01,process,,q,,\n", encoding="utf-8")
    ok, why = judges.blind_grades_saved(sheet, tmp_path)
    assert not ok and "1 of 2" in why                    # one question still blank
    sheet.write_text(head + "T01,grounding,,q,yes,\nT01,process,,q,no,\n", encoding="utf-8")
    assert not judges.blind_grades_saved(sheet, tmp_path)[0]          # filled but never committed
    _git(tmp_path, "add", "sheet.csv"); _git(tmp_path, "commit", "-qm", "grades")
    assert judges.blind_grades_saved(sheet, tmp_path) == (True, "grades filled in and committed")
    sheet.write_text(head + "T01,grounding,,q,no,\nT01,process,,q,no,\n", encoding="utf-8")
    ok, why = judges.blind_grades_saved(sheet, tmp_path)
    assert not ok and "uncommitted" in why               # edited after the commit


def test_spend_counts_every_recorded_call(tmp_path):
    (tmp_path / "a.jsonl").write_text(json.dumps({"usage": {"cost": 0.5}}) + "\n"
                                      + json.dumps({"usage": {"error": "x"}}) + "\n", encoding="utf-8")
    (tmp_path / "b.jsonl").write_text(json.dumps({"usage": {"cost": 0.25}}) + "\n", encoding="utf-8")
    assert judges.spent_so_far(tmp_path) == 0.75
