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


# December expansion, James's 31 tasks: the no-JSON runs James hand-checked and found correct
# (review/failure_review_james_expansion_*.csv, tag format_no_json). Claude er-analyst-0017 run 3
# also had no JSON block but was wrong (wrong_tool_or_args). Ciara's 29 tasks: the 12 of 15 no-JSON runs she
# hand-checked and found correct (review/failure_review_ciara_expansion_*.csv); the other 3 were wrong
# (Claude hf-quant-0007 runs 1-2, ORCIDO1 hf-quant-0007 run 3).
EXPANSION_HAND_CORRECT = {
    ("anthropic/claude-sonnet-5.5", "er-analyst-0011", 2), ("anthropic/claude-sonnet-5.5", "er-analyst-0012", 3),
    ("anthropic/claude-sonnet-5.5", "er-analyst-0015", 1), ("anthropic/claude-sonnet-5.5", "er-analyst-0015", 2),
    ("anthropic/claude-sonnet-5.5", "er-analyst-0018", 1), ("anthropic/claude-sonnet-5.5", "er-analyst-0022", 2),
    ("anthropic/claude-sonnet-5.5", "er-analyst-0024", 1), ("anthropic/claude-sonnet-5.5", "er-analyst-0024", 2),
    ("anthropic/claude-sonnet-5.5", "er-analyst-0024", 3), ("anthropic/claude-sonnet-5.5", "wm-advisor-0018", 1),
    ("anthropic/claude-sonnet-5.5", "wm-advisor-0018", 2), ("openai-api/orchid/orchid01", "er-analyst-0012", 3),
    # Ciara's tasks
    ("anthropic/claude-sonnet-5.5", "hf-analyst-0003", 1), ("anthropic/claude-sonnet-5.5", "hf-pm-0010", 2),
    ("anthropic/claude-sonnet-5.5", "hf-pm-0016", 3), ("anthropic/claude-sonnet-5.5", "hf-quant-0010", 1),
    ("anthropic/claude-sonnet-5.5", "hf-quant-0010", 2), ("anthropic/claude-sonnet-5.5", "hf-quant-0010", 3),
    ("anthropic/claude-sonnet-5.5", "hf-quant-0012", 2), ("anthropic/claude-sonnet-5.5", "pe-assoc-0007", 2),
    ("anthropic/claude-sonnet-5.5", "pe-assoc-0008", 2), ("anthropic/claude-sonnet-5.5", "pe-assoc-0009", 2),
    ("anthropic/claude-sonnet-5.5", "pe-assoc-0012", 1), ("anthropic/claude-sonnet-5.5", "pe-assoc-0012", 3),
}
HAND_CORRECT = HAND_CORRECT | EXPANSION_HAND_CORRECT

# The other 4, and why they failed (Ciara's failure review; report 5.1 for pe-assoc-0003)
HAND_WRONG = {
    ("anthropic/claude-sonnet-5.5", "hf-quant-0004", 1): "wrong top 10",
    ("anthropic/claude-sonnet-5.5", "pe-assoc-0003", 2): "excluded SBA Communications (SBAC), not financial by its code",
    ("anthropic/claude-sonnet-5.5", "pe-assoc-0003", 3): "excluded SBA Communications (SBAC), not financial by its code",
    ("anthropic/claude-sonnet-5.5", "hf-pm-0007", 3): "top 3 right; rubric 6/10 by hand, below the pass mark",
}
