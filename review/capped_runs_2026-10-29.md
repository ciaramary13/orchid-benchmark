# Why 10 pilot runs hit the 60-message limit (J5)

**Answer:** none of them wandered. The harness works (the one-tool and two-call checks pass on both models: `review/harness_checks_2026-10-29.md`). The capped runs had three causes:
1. **6 runs lost data to truncation.** Inspect shows the agent only the first 16 KB of any tool result, and the index-member, fundamentals and futures results were 2–3 times that. The agent saw about a third of the 500 S&P members, then spent 50–70 calls rebuilding the missing ids one search at a time.
2. **4 runs needed more calls than the limit allows.** Every call was distinct and succeeded, with progress at each step. A tool that takes one currency or contract per call needs about 62 calls for 31 currencies.
3. **2 GLM runs looped on its own malformed calls.** It sent missing or quoted dates, got the same error back, and repeated the call.

Claude never repeated a call.

Reproduce with `python -m harness.classify_capped logs/pilot`.

| Task | Model | Calls (distinct) | Repeated | Errors | Truncated results | Main cause | Detail |
|---|---|---|---|---|---|---|---|
| hf-pm-0007 FX carry, 31 currencies | Claude | 63 (63) | 0 | 1 | 0 | Too many calls needed | One `get_fx_rate` call per currency and rate type (spot + forward = 62). The one error was correct: BRL has no 3-month forward |
| hf-pm-0007 | GLM | 63 (63) | 0 | 1 | 0 | Too many calls needed | Same. Its last message: "I now have all 31 3M forwards and 18 spot rates" (still progressing) |
| hf-quant-0004 momentum, 500 stocks | Claude | 59 (59) | 0 | 0 | 4 | **Truncation** | `get_index_members` 53,092 B → agent saw 16,384 B (~31% of members). Then 50 `search_company` calls to recover ids; three `get_prices` results also truncated (18–21 KB) |
| hf-quant-0004 | GLM | 74 (74) | 0 | 6 | 1 | **Truncation** | Same member-list truncation. Called `get_index_members` 12 times and 58 searches; its last message cites "my reading of the truncated member list" |
| pe-assoc-0003 leverage, ~400 cos. | Claude | 77 (77) | 0 | 3 | 2 | **Truncation** | Member list 52,959 B → 16,384 B; one `get_fundamentals` batch 63,662 B → 16,384 B. Then 70 searches |
| pe-assoc-0003 | GLM | 70 (70) | 0 | 0 | 1 | **Truncation** | Member list truncated; 69 searches |
| hf-quant-0005 futures screen, 34 series | Claude | 59 (59) | 0 | 7 | 1 | Too many calls needed + truncation | One call per contract (~13 rolls × 34 series); a contract list of 29 KB truncated; 7 NO_DATA errors from asking for a settlement on a non-trading day |
| hf-quant-0005 | GLM | 61 (61) | 0 | 0 | 2 | Too many calls needed + truncation | Same; it had computed orange juice correctly (+68.1%) and was moving on to heating oil |
| hf-pm-0006 exposure report | GLM | 80 (28) | 52 | 78 | 0 | **Error loop** (model) | 78 BAD_INPUT errors: `get_prices` sent without `start_date`/`end_date`, repeated after each identical error |
| wm-advisor-0002 Sharpe ratio | GLM | 33 (9) | 24 | 29 | 0 | **Error loop** (model) | Dates sent wrapped in extra quotes (`'"2020-01-31"'`); the same call repeated 23 times |

## What it means for Andrea's question
- **The harness passes the basic test.** Calls succeed, results reach the agent, and earlier results stay usable (J2, J3 on both models).
- **The 16 KB truncation is a harness setting**, Inspect's default `max_tool_output`, not a model limit. It's the main cause in 6 of 10 capped runs. Fixing it comes before any decision on batch tools.
- **"Too many calls needed" remains on FX carry and the futures screen** even without truncation. That is the evidence for list inputs or a Python tool, the options Andrea put on hold until now.
- **No run wandered without stopping**, so the stopping guidance needs no change. Error handling does: GLM's two loops are what a prompt change can address (J6).

## Harness fixes (James)
1. Raise `max_tool_output` so a full member list (53 KB) and a fundamentals batch (64 KB) fit, and say so in the run log.
2. Add error-handling guidance to the system prompt (J6).

## Tool problems passed to Ciara (C4; her call, not changed here)
1. **`get_index_members` is 53 KB for 500 members**, more than an agent is shown by default. A compact option (ids and tickers only) or paging would make it fit at any limit.
2. **`get_fundamentals` with many ids reached 64 KB**: same issue; a way to request only the items needed is already there, but the output per company is large.
3. **`get_futures_prices` contract lists reach 29–31 KB.**
4. **Quoted dates** (`'"2020-01-31"'`) get BAD_INPUT. Accept them by stripping the stray quotes, or keep the error as realistic friction? One GLM run looped on it.
5. **One item per call:** `get_fx_rate` (one currency) and `get_futures_prices` (one contract) are why FX carry and the futures screen need 60+ calls. List inputs are on hold until Andrea sees this evidence.
