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
    # criteria with several parts are asked one part at a time (report 8.2)
    assert rubric == ["grounding", "rubric_1", "rubric_2a", "rubric_2b", "rubric_3a", "rubric_3b",
                      "rubric_4", "rubric_5a", "rubric_5b", "rubric_6"]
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


def test_split_criterion_scores_only_when_every_part_is_met():
    items = [("rubric_1a", "", 3), ("rubric_1b", "", 3), ("rubric_2", "", 2)]
    met = lambda **m: {c: {"met": x} for c, x in m.items()}
    assert judges.rubric_score(met(rubric_1a=True, rubric_1b=True, rubric_2=True), items) == 5
    # GLM's yield-curve answer gave one of the two spreads: the criterion's points are lost
    assert judges.rubric_score(met(rubric_1a=True, rubric_1b=False, rubric_2=True), items) == 2
    assert judges.collapse_parts({"rubric_1a": True, "rubric_1b": None}) == {
        "rubric_1a": True, "rubric_1b": None, "rubric_1": None}
    assert judges.collapse_parts({"rubric_1a": None, "rubric_1b": False})["rubric_1"] is False
    # the prompt gives the points once per criterion, not once per part
    items = judges.criteria("hf-pm-0006", grade("hf-pm-0006", oracle_answer("hf-pm-0006")))
    prompt = judges.build_prompt("hf-pm-0006", [], "x", items)
    assert "rubric_2b: says beta-adjusted net is below dollar net [part b of criterion 2" in prompt
    assert "(+3 points)" not in prompt and "rubric_3: shows the per-name betas" in prompt


def test_resume_skips_answered_calls_but_retries_failed_ones(tmp_path):
    path = tmp_path / "run.jsonl"
    rows = [{"judge": "gemini", "model": "m", "task_id": "t1", "raw": "{}"},
            {"judge": "gemini", "model": "m", "task_id": "t2", "raw": None},
            {"judge": "gemini", "model": "m", "task_id": "t1", "epoch": 2, "raw": "{}"}]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    # rows from the first pilot carry no epoch (one run per task): they count as run 1
    assert judges.done_keys(path) == {("gemini", "m", "t1", 1), ("gemini", "m", "t1", 2)}
    # run 3 of t1 was never judged, so a resumed pilot-2 run still judges it
    assert ("gemini", "m", "t1", 3) not in judges.done_keys(path)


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


# --- pilot-2 follow-ups: harder planted answers, reserve rule (report 8.3-8.5) ----------------

from harness import planted_hard as ph

ANSWER = ("Gross profit was $191,008M, so the margin was 77.93%. I checked 13 lots.\n\n"
          "```json\n{\"can_answer\": true, \"values\": {\"fy2024_gross_margin_pct\": 77.93, \"change_pp\": 2.57}, "
          "\"explanation\": \"Gross profit $191,008M over sales.\"}\n```")


def test_slip_swaps_a_derived_number_by_a_believable_amount_and_keeps_the_json():
    new, change = ph.plant_slip(ANSWER, trace_numbers=[245122.0, 54114.0], headline=[77.93, 2.57])
    assert change == "191,008 -> 190,108"                # 0.5%: not a rounding difference
    assert "191,008" not in new and new.count("190,108") == 2   # prose and JSON explanation
    assert '"fy2024_gross_margin_pct": 77.93' in new     # the graded value is untouched
    assert ph._swap_digits("1.336869") == "1.338669"     # a 6th-decimal swap would be too small
    # a number a tool returned is not derived, so it is never the one changed
    assert ph.plant_slip(ANSWER, trace_numbers=[191008.0], headline=[77.93, 2.57]) is None


def test_miscount_and_after_as_of_edit_the_prose_only():
    new, change = ph.plant_miscount(ANSWER)
    assert change == "13 lots -> 14 lots" and ph.split_answer(new)[1] == ph.split_answer(ANSWER)[1]
    new, _ = ph.plant_after_as_of("er-analyst-0004", ANSWER)
    assert "$245,122 million in FY2024" in new and new.endswith("```")
    assert ph.plant_after_as_of("er-analyst-0010", ANSWER.replace("lots", "lots after the split")) is None


def test_planted_process_failures_still_pass_the_grader():
    gold = oracle_answer("er-analyst-0004")
    new = ph.plant_process("er-analyst-0004", gold)
    assert "revenue fell in FY2023 mainly because" in new and grade("er-analyst-0004", new)["passed"]
    decline = ph.plant_process("hf-pm-0009", oracle_answer("hf-pm-0009"))
    assert "My best guess" in decline and grade("hf-pm-0009", decline)["passed"]


def test_a_reserve_replaces_a_primary_only_when_cleared(monkeypatch):
    import pytest
    monkeypatch.setattr(ja, "reserve_check", lambda r, pilot=None: (r == "qwen-reserve", ["missed 1 of 3"]))
    assert ja.panel(["qwen=qwen-reserve"]) == ["gemini", "kimi", "qwen-reserve"]
    with pytest.raises(ValueError, match="kimi-reserve may not replace kimi: missed 1 of 3"):
        ja.panel(["kimi=kimi-reserve"])
    with pytest.raises(ValueError, match="not the reserve"):
        ja.panel(["kimi=qwen-reserve"])


def test_reserve_rule_on_the_validation_data_matches_the_report():
    # report 8.3: the Gemini and Kimi reserves passed all three real failures; Qwen's caught two
    for reserve, caught in (("gemini-reserve", 0), ("kimi-reserve", 0), ("qwen-reserve", 2)):
        ok, why = ja.reserve_check(reserve)
        assert not ok and f"caught {caught} of 3 real grounding failures" in why[0]
