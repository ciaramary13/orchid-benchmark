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
