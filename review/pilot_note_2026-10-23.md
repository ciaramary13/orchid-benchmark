# Pilot, 23 October 2026: results and what broke

**Bottom line.** The whole pipeline ran end to end on 2 real models. Claude Sonnet 5.5 passed 26 of 30 tasks and GLM-5.3 passed 22. Every one of Claude's failures, and most of GLM's, came from running out of messages on tasks that cover many items, not from wrong finance. That is a harness and tool-design problem, and it is fixable. Total cost: $4.97.

## Setup
- **Models** (our choice for the pilot, through Orchid's OpenRouter key):
  - `anthropic/claude-sonnet-5.5`, frontier;
  - `z-ai/glm-5.3`, open-weight.
  - Gemini is left out because it was suggested as the judge.
- **Runs:** 30 tasks, 1 run each; provider default temperature.
- **Agent:** Inspect's `react` agent with the 11 tools, the task date in the system prompt, a limit of 60 messages, and one JSON answer at the end.
- **Grades** are from the first automatic graders; hand grades and judge checks are still to do. Traces: `logs/pilot/`; sheet: `review/hand_grades_2026-10-24.csv`.

## Results (automatic grader)

| Category | Claude Sonnet 5.5 | GLM-5.3 |
|---|---|---|
| Lookup (6) | 6 | 5 |
| Calculation (11) | 11 | 9 |
| Screen (3) | 0 | 0 |
| Analysis (4) | 3 | 2 |
| Trap (3) | 3 | 3 |
| Decline (3) | 3 | 3 |
| **Total (30)** | **26** | **22** |
| Median time / tokens per task | 9 s / 27k | 26 s / 26k |

## What broke
1. **Tasks over many items hit the 60-message limit** (Claude 4 of 4 failures, GLM 4 of 8). This hit the FX carry task (31 currencies), the futures screen (34 series), the momentum screen (500 stocks) and the leverage screen (~400 companies). The agents fetched one item per call and never got to answer. Causes:
   - `get_fx_rate` and `get_futures_prices` take one currency or contract per call;
   - the agent has no calculator or Python tool, which the Project Guide lists, so it must rank hundreds of numbers in its head.
2. **GLM tool-argument errors led to loops** (2 tasks). It wrapped dates in literal quotes (`'"2020-01-31"'`) or dropped them, got `BAD_INPUT` back, and retried until the limit.
3. **Answer format** (1 task). GLM gave the right WTI price (−$37.63) with no JSON block, so the strict grader fails it. Another GLM answer left its JSON block unclosed; the grader now accepts that (fixed after the run, and old traces re-graded).
4. **One ambiguous task** (`er-analyst-0009`). "3-day move (day before to day after)" was read by GLM as two trading days, not three. Its excess return still matched exactly. The query now names the dates.
5. **Not yet tested:**
   - No model asked for a date after the task's, so the as-of cap never fired.
   - The trap and decline answers look right on a spot check: both models corrected the false MSFT premise, used 100 − price for the Australian bond, and declined the three no-data questions. But those written parts need the judge or hand grades.

## Hand grades (first pass)
A third reviewer (a friend of James's, not on the team) hand-graded all 60 traces in James's place. Their grades agree with the automatic grader on **59 of 60 (98.3%), Cohen's κ = 0.95**. Hand-graded totals: Claude 26/30, GLM 23/30.
- **The one disagreement** is GLM's correct WTI answer with no JSON block: the human passed it, the grader failed it on format.
- **Their failure tags:** 10 of 11 fails are `gave_up_or_looped` (the message limit); 1 is `wrong_period` (`er-analyst-0009`, since reworded).
- **Caveats:** this reviewer could see the automatic grade while grading.

## Hand grades (Ciara, blind, 30 Oct)
Ciara graded all 60 traces **blind**: the models shown as A/B, with no automatic grade and no other reviewer's grades visible.
- **Agreement with the automatic grader: 59 of 60, Cohen's κ = 0.95.** With the third reviewer: 60 of 60.
- **Her totals:** Claude 26/30, GLM 23/30.
- **The only disagreement is the same one:** GLM's correct WTI answer without a JSON block, which both humans passed.
- **Next:** James grades a sample of at least 30 of the same traces (B2), to measure agreement between the two students before testing the LLM judges.

## Hand grades (James, blind sample, 3 Nov)
James graded **30 of the 60 traces blind** (B2): half of each category, in random order, models shown as A/B at random per row, with no automatic or other hand grades visible. Sheet: `review/James_hand_grades.csv`; made and compared with `review/hand_grade_sample.py`.
- **Agreement with Ciara: 29 of 30, Cohen's κ = 0.89.** Same against the automatic grader: 29 of 30, κ 0.89.
- **The one disagreement:** `wm-advisor-0004` (Claude), the tax-loss harvesting analysis. James scored it 6/10 on the rubric (fail; the pass mark is 7), because the per-lot losses and the short-/long-term split weren't established and the wash-sale explanation was incomplete. Ciara and the grader passed it. A rubric-scored written answer is exactly where graders differ, so it's a useful test case for the LLM judges (C3).
- The sample didn't include GLM's WTI answer with no JSON block (the earlier disagreement).

## What we'll change (to agree with Orchid)
- Let the FX and futures tools take a list, and/or add a Python tool, and raise the message limit for screens. Then re-run the four many-item tasks.
- Decide whether tools should accept quoted dates or keep the strict error as realistic friction.
- Decide whether a correct answer without the JSON block passes (the one human/grader disagreement).
- Finish the student-vs-student agreement check (B2), then test the LLM judges on these 60 traces against the hand grades (Cohen's κ) before scaling up.
- Next run: 3 epochs per task and more models (guide: ≥ 5 models, ≥ 3 runs).
