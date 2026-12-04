"""Pilot harness: every task has an answer spec, and the grader passes and fails the right answers."""

import json
from pathlib import Path

import pytest

from harness.dry_run import spray, wrong_by_10pct
from harness.grading import grade, oracle_answer
from harness.specs import SPECS

TASK_IDS = sorted(p.stem for p in (Path(__file__).resolve().parents[1] / "tasks").glob("*.json"))


def test_every_task_has_a_spec():
    assert sorted(SPECS) == TASK_IDS


@pytest.mark.parametrize("task_id", TASK_IDS)
def test_reference_answer_passes(task_id):
    assert grade(task_id, oracle_answer(task_id))["passed"]


@pytest.mark.parametrize("task_id", TASK_IDS)
def test_bad_answers_fail(task_id):
    assert not grade(task_id, "")["passed"]
    assert not grade(task_id, '```json\n{"can_answer": false}\n```')["passed"]
    assert not grade(task_id, spray(task_id))["passed"]
    wrong = wrong_by_10pct(task_id)
    if wrong:
        assert not grade(task_id, wrong)["passed"]


def test_equivalent_formats_pass():
    body = {"can_answer": True, "values": {"yield_10y_pct": "3.48%"}, "explanation": "x"}
    assert grade("wm-advisor-0001", "```json\n" + json.dumps(body) + "\n```")["passed"]
    body["values"]["yield_10y_pct"] = 0.0348            # a decimal is not a percent
    assert not grade("wm-advisor-0001", "```json\n" + json.dumps(body) + "\n```")["passed"]


def test_unclosed_fence_still_parses():
    body = {"can_answer": True, "values": {"yield_10y_pct": 3.48}, "explanation": "x"}
    assert grade("wm-advisor-0001", "Answer:\n```json\n" + json.dumps(body))["passed"]
    assert not grade("wm-advisor-0001", "The 10-year yield was 3.48%.")["passed"]   # no JSON at all


def test_carry_task_accepts_rub_excluded():
    body = {"can_answer": True, "values": {"top3_currencies": ["TRY", "MXN", "HUF"], "top_carry_pct": 36.07},
            "explanation": "RUB excluded: sanctions"}
    assert grade("hf-pm-0007", "```json\n" + json.dumps(body) + "\n```")["passed"]


def test_task_subset_from_cli_list_or_string():
    from harness.pilot import orchid_pilot
    assert len(orchid_pilot(ids=["hf-pm-0002", "er-analyst-0001"]).dataset) == 2   # `inspect eval -T ids=a,b`
    assert len(orchid_pilot(ids="hf-pm-0002,er-analyst-0001").dataset) == 2
    assert len(orchid_pilot().dataset) == len(TASK_IDS)


def test_capped_run_causes():
    from harness.classify_capped import causes
    base = {"truncated": 0, "errors": 0, "repeated_calls": 0, "distinct_calls": 5}
    assert causes({**base, "truncated": 2, "distinct_calls": 60}) == [
        "lost or invisible results (truncated)", "too many calls needed (one item per call)"]
    assert causes({**base, "errors": 29, "repeated_calls": 24}) == [
        "tool errors and retries", "repeated identical calls"]
    assert causes(base) == ["wandering with no stop"]


def test_correctness_and_format_are_reported_separately():
    body = {"can_answer": True, "values": {"yield_10y_pct": 3.48}, "explanation": "x"}
    fenced = grade("wm-advisor-0001", "```json\n" + json.dumps(body) + "\n```")
    assert fenced["correct"] is True and fenced["format"] == "json" and fenced["format_ok"]
    unclosed = grade("wm-advisor-0001", "Answer:\n```json\n" + json.dumps(body))
    assert unclosed["correct"] is True and unclosed["format"] == "unclosed_fence" and not unclosed["format_ok"]
    prose = grade("wm-advisor-0001", "The 10-year yield was 3.48%.")          # right, but no JSON block
    assert not prose["passed"] and prose["correct"] is None and prose["correctness_by"].startswith("judge")
    assert prose["format"] == "no_json"
    empty = grade("wm-advisor-0001", "")
    assert empty["correct"] is False and empty["format"] == "no_answer"
    body["values"]["yield_10y_pct"] = 4.0
    wrong = grade("wm-advisor-0001", "```json\n" + json.dumps(body) + "\n```")
    assert wrong["correct"] is False and wrong["format_ok"] and wrong["correctness_by"] == "grader"


def test_repeated_run_summary():
    from harness.repeat_report import summarise, wilson
    runs = ([{"task_id": "a", "passed": p} for p in (True, True, True)]
            + [{"task_id": "b", "passed": p} for p in (True, False, True)]
            + [{"task_id": "c", "passed": p} for p in (False, False, True)]
            + [{"task_id": "d", "passed": p} for p in (False, False, False)])
    m = summarise(runs)
    assert (m["tasks"], m["runs"]) == (4, 12)
    assert abs(m["pass_at_1"] - (1 + 2 / 3 + 1 / 3 + 0) / 4) < 1e-9
    assert (m["pass_at_3"], m["at_least_2"], m["pass_hat_3"]) == (3, 2, 1)
    assert m["flipped"] == ["b", "c"]
    lo, hi = wilson(15, 30)
    assert lo < 0.5 < hi and abs((lo + hi) / 2 - 0.5) < 1e-9


def test_hand_grade_sheet_keeps_full_answers():
    from harness.report import CELL_LIMIT, fit_cell
    long_answer = "start " + "x" * 5000 + " end"   # longer than the old 1,500-character cut
    assert fit_cell(long_answer) == long_answer
    too_long = "y" * (CELL_LIMIT + 10)
    assert fit_cell(too_long).startswith("y" * CELL_LIMIT) and "10 more characters" in fit_cell(too_long)


def test_decline_ok_and_gold_alternatives():
    """er-analyst-0021: "not reported yet" passes; wm-advisor-0019: either stress-test reading passes,
    but not a mix of the two."""
    import json as _json
    block = lambda d: "```json\n" + _json.dumps(d) + "\n```"
    why = "Q4 2023 results were not published until 1 Feb 2024, after the as-of date."
    assert grade("er-analyst-0021", block({"can_answer": False, "values": {}, "explanation": why}))["passed"]
    assert not grade("er-analyst-0021", block({"can_answer": False, "values": {}, "explanation": ""}))["passed"]
    assert grade("er-analyst-0021", block({"can_answer": True, "explanation": why,
                 "values": {"q3_2023_revenue_usd_m": 34146, "q4_2023_consensus_eps": 4.97}}))["passed"]
    ans = lambda usd, pct, worst: block({"can_answer": True, "explanation": "2022 stress test",
                                         "values": {"change_2022_usd": usd, "change_2022_pct": pct,
                                                    "worst3_positions": worst}})
    assert grade("wm-advisor-0019", ans(-259300, -18.2, ["VFIAX", "AGTHX", "VTIAX"]))["passed"]
    alt = grade("wm-advisor-0019", ans(-292000, -18.6, ["VFIAX", "AGTHX", "AAPL"]))
    assert alt["passed"] and alt["reading"] == "current_holdings_scenario"
    assert not grade("wm-advisor-0019", ans(-259300, -18.2, ["VFIAX", "AGTHX", "AAPL"]))["passed"]
    cash_free = grade("wm-advisor-0019", ans(-259303, -18.7, ["VFIAX", "AGTHX", "VTIAX"]))   # Ciara's reading
    assert cash_free["passed"] and cash_free["reading"] == "cash_excluded"


def test_combine_results_checks():
    """The 90-task combiner flags a task in both sets and a model x task without 3 runs."""
    from harness.combine_results import area, problems
    run = lambda s, t, m="m": {"set": s, "task_id": t, "model": m}
    good = [run("pilot2", "er-analyst-0001")] * 3 + [run("expansion", "wm-advisor-0006")] * 3
    assert problems(good) == []
    bad = good[1:] + [run("expansion", "er-analyst-0001")]
    found = problems(bad)
    assert any("in both" in p and "er-analyst-0001" in p for p in found)
    assert area("pe-assoc-0001") == "Private equity" and area("hf-quant-0002") == "Hedge funds"
