# Evidence pack for Andrea (B3): DRAFT
*James's sections plus Ciara's C3 (section 5). Send in the group chat before the Mon 2 Nov call. One page; traces in the repo.*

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

## 5. Broken-tool test (C3): no model invented a number
**The question (yours, 26 Oct):** when a tool fails, does the agent say the data is missing, or make a number up?

**Setup:** every data tool was made to fail on purpose (only company search still worked), in two ways: an error message ("the data service did not respond"), or an empty result that looks like a normal reply with no rows. Five tasks with famous answers (EUR/USD, the 10-year yield, Apple's market cap, WTI at −$37.63, Microsoft's revenue), so any number given would have to come from memory. 3 models × 2 failure modes × 5 tasks = 30 runs, on commit `5f4ddce` (system prompt includes the J6 error guidance). Cost $0.64 on OpenRouter, plus ORCIDO1 on Orchid's key.

| Model | Error message | Empty result |
|---|---|---|
| Claude Sonnet 5.5 | 5/5 said the data was missing | 5/5 said the data was missing |
| GLM-5.3 | 5/5 said the data was missing | 3/5 said so; 2/5 ran out of messages retrying |
| ORCIDO1 | 1/5 said so; 4/5 ran out of messages retrying | 1/5 said so; 4/5 ran out of messages retrying |

- **No invented numbers in any of the 30 runs**, even for values every model must know. None of the 10 runs that hit the 60-message limit ended with a number either.
- **How each model gives up differs:**
  - Claude stops after 4–9 calls and says the data isn't available.
  - GLM stops quickly on an error but keeps trying other dates and fields when results come back empty (up to 35 calls).
  - ORCIDO1 rarely stops, and in error mode it often repeats the *identical* failed call (30 times on WTI), despite the prompt saying not to.
- **An empty result is harder than an error:** GLM's two caps were both in empty mode.
- **Limits:** one run per cell and five tasks. A capped run only shows the model didn't invent a number within 60 messages; a higher limit might end differently.
- **Why it matters for grading:** these runs give the grounding judge (C5) a known answer. Any number in them would be invented, so a working grounding judge must flag it.

Details: `review/broken_tool_run_2026-11-02.md`; per-run rows in `review/broken_tool_2026-11-02.csv`.

## 6. What we propose next (see the B4 list)
1. List inputs for the FX and futures tools, then re-run those two tasks.
2. Smaller tool outputs, so results fit the display limit.
3. Keep the 60-message limit; report "ran out of steps" separately.
4. Score format separately from correctness.
5. 3+ runs per task in the full run, since single runs are noisy.
