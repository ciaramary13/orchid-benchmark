# Evidence pack for Andrea (B3): DRAFT
*James's sections are done; Ciara adds C3 (section 5). Send in the group chat before the Mon 2 Nov call. One page; traces in the repo.*

## 1. Does the harness work? Yes.
**One-tool test** (EUR/USD on 30 Dec 2022): on both models, the call succeeded, the stored value (0.93422997 EUR per USD) reached the agent, and the answer used it (1.0704 USD per EUR).

**Two-call test** (look up Microsoft's id, then its FY2024 revenue): on both models, call 2 used the id from call 1, and the answer reported both values. So the first result stays usable after the second arrives.

**ORCIDO1 passes both tests** (`orchid01` through Orchid's OpenAI-compatible API), so it supports tool calling and can take the full benchmark.

Details: `review/harness_checks_2026-10-29.md`, `review/harness_checks_orchid01_2026-10-31.md`.

## 2. Why 10 pilot runs hit the 60-message limit
No run wandered without stopping. There were three causes:
- **6 runs: lost data to truncation.** Inspect shows the agent only the first 16 KB of a tool result. The S&P 500 member list is 53 KB, so agents saw about a third of it and spent 50–70 calls rebuilding ids.
- **4 runs: one item per call.** FX carry needs 62 calls for 31 currencies; the futures screen ~13 per series. Every call was distinct and successful, and the agents were progressing.
- **2 runs: GLM error loops.** It sent malformed dates, got the same error back, and repeated the call.

Table: `review/capped_runs_2026-10-29.md`.

## 3. What changed, and the re-run of the 8 affected tasks
**The changes:**
- the result display limit went from 16 KB to 64 KB;
- the system prompt now tells the agent what to do after a tool error or a truncated result (stopping guidance unchanged: no evidence for it).

**The re-run** (8 tasks × 2 models, ~$8.60):
- **Capped runs fell from 10 to 7.** Both truncated screens now complete: Claude's leverage screen and GLM's momentum screen pass.
- **Claude's momentum screen now finishes with a real error:** 9 of 10 stocks; it left out Target. That's what the benchmark should measure.
- **FX carry and the futures screen still cap on both models with only distinct, successful calls.** One item per call is now the clear bottleneck.
- **GLM's remaining loops trace to `get_prices`**, which declares its dates optional but requires them. Ciara is reviewing that tool.
- **Claude gave one fully correct answer without the JSON block.** Format compliance varies.

Details: `review/rerun_j7_2026-10-29.md`.

## 4. Hand grades
**Ciara graded all 60 pilot traces blind** (models shown as A/B, no automatic grade visible).
- **Agreement with the automatic grader: 59/60, Cohen's κ = 0.95.**
- A second, non-blind reviewer agreed with her on all 60.
- The only disagreement is a correct answer without the JSON block, which both humans passed.

James's own sample of 30 traces, to measure student-vs-student agreement, is next.

## 4b. Grading format (deterministic checks)
A regex-style grader that reads numbers from the answer text agrees with ours on 57 of 60 pilot answers. But it passes 26 of 27 "list every number" answers; ours passes none.

**Proposal:** keep the JSON grader as the correctness check, score format compliance separately, and send answers without a JSON block to the judges.

Details: `review/grading_format_proposal_2026-10-29.md`.

## 5. Broken-tool test (C3): *Ciara to add*
*When a tool fails on purpose, does each model report the missing data or invent a number? Results from `review/broken_tool_report.py`.*

## 6. What we propose next (see the B4 list)
1. List inputs for the FX and futures tools, then re-run those two tasks.
2. Smaller tool outputs, so results fit the display limit.
3. Keep the 60-message limit; report "ran out of steps" separately.
4. Score format separately from correctness.
5. 3+ runs per task in the full run, since single runs are noisy.
