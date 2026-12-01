"""Pilot-2 answers with no JSON block that the task authors hand-checked and found correct
(James: 5, Ciara: 2 Claude + 1 GLM). The other no-JSON answers (4 of the 12) were checked and found
wrong. Used by harness.report_charts (hand-checked pass rates) and harness.judge_agreement (the
missing-JSON fallback test, report 8.4). Keys: (model, task_id, run)."""

HAND_CORRECT = {
    ("anthropic/claude-sonnet-5.5", "er-analyst-0009", 2), ("anthropic/claude-sonnet-5.5", "er-analyst-0009", 3),
    ("anthropic/claude-sonnet-5.5", "hf-pm-0001", 3), ("anthropic/claude-sonnet-5.5", "hf-quant-0004", 2),
    ("anthropic/claude-sonnet-5.5", "wm-advisor-0005", 3), ("anthropic/claude-sonnet-5.5", "hf-pm-0009", 3),
    ("anthropic/claude-sonnet-5.5", "wm-advisor-0003", 3), ("z-ai/glm-5.3", "hf-pm-0002", 1),
}

# The other 4, and why they failed (Ciara's failure review; report 5.1 for pe-assoc-0003)
HAND_WRONG = {
    ("anthropic/claude-sonnet-5.5", "hf-quant-0004", 1): "wrong top 10",
    ("anthropic/claude-sonnet-5.5", "pe-assoc-0003", 2): "excluded SBA Communications (SBAC), not financial by its code",
    ("anthropic/claude-sonnet-5.5", "pe-assoc-0003", 3): "excluded SBA Communications (SBAC), not financial by its code",
    ("anthropic/claude-sonnet-5.5", "hf-pm-0007", 3): "top 3 right; rubric 6/10 by hand, below the pass mark",
}
