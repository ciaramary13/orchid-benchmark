# Deterministic grading and answer-format errors (J8)

## What we compared
- **Our grader:** reads one structured answer, the JSON block, and checks each named field against the gold within the task's tolerance.
- **A regex-style grader:** reads numbers, tickers and keywords straight from the answer text; no JSON needed.

Both use the same tolerances. Reproduce with `python -m harness.regex_compare logs/pilot`.

| Test | Our JSON grader | Regex-style grader |
|---|---|---|
| Pilot answers (60): agreement | n/a | **57 of 60 agree** |
| GLM's correct WTI answer (−$37.63) with no JSON block | fail (format) | **pass** (what the human reviewer said) |
| Tax-loss task (both models) | pass | fail: the text patterns miss lot ids like "L01" |
| Reference answers pass (oracle check) | 30 of 30 | 29 of 30 |
| Empty answer, blanket refusal | fail on every task | fail on every task |
| **"List every number" answer** | **fails every task** | **wrongly passes 26 of 27 ordinary tasks** |

## Proposal for Andrea

Keep **deterministic checks on one structured answer** as the primary correctness score. Reading numbers from free text is more forgiving of format, but it's easy to game. An answer that lists many candidate numbers passed 26 of 27 tasks under the regex grader and none under ours, which is the failure the Project Guide warns about. Text extraction also proved brittle on identifiers (it missed lot ids like "L01").

But score **format compliance separately** rather than letting it decide correctness:
- When the JSON block is present, correctness comes from it, as now.
- When it's missing, the answer is passed to the LLM judges (or a human) to decide correctness from the text, and it's recorded as a **format failure**.

Each model then gets three numbers:
1. **correctness**;
2. **format compliance rate**;
3. **strict score** (correct *and* compliant).

In the pilot, that would count GLM's WTI answer as correct but non-compliant: 1 format failure in 60 answers. That's the verdict the human reviewer gave, and the only case where human and grader disagreed. **Andrea decides which number is the headline.** We'd suggest correctness, with format compliance reported beside it, since firms care about both.
