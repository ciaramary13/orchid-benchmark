# FX and futures list inputs: re-run (J2) and ORCIDO1's first full pilot (J6), 9 Nov

Both ran on `main` at `c76bccd` (list inputs merged, PR #19), with the 60-message limit and the 64 KB display limit unchanged. A 40-minute limit per task was added to contain a runaway reply; no task reached it. Cost: about **$6.90** on OpenRouter (the key is at $27.84 of $50), most of it Claude's futures run (2.9m tokens). ORCIDO1 ran on Orchid's own key.

## 1. Did batching help? (run scope: targeted re-run, 1 run per model and task)

| Task | Model | 2 Nov (one item per call) | 9 Nov (with list inputs) |
|---|---|---|---|
| hf-pm-0007 FX carry (31 currencies) | Claude | ❌ capped, 63 calls | ⚠️ **finished in 4 calls, 9 messages.** Numbers match the gold (TRY 36.1%, RUB 17.5%, MXN 6.2%), but no JSON block: a format failure, with correctness left to a judge |
| | GLM | ❌ capped, 56 calls | ✅ **pass, 2 calls, 6 messages** |
| | ORCIDO1 | not run | ✅ **pass, 4 calls, 11 messages** |
| hf-quant-0005 futures screen (34 series) | Claude | ❌ capped, 53 calls | ✅ **pass on the grader, 22 calls, 42 messages** (see caveat) |
| | GLM | ❌ capped, 48 calls | ❌ capped: 35 calls, only 3 used a list, 56 messages |
| | ORCIDO1 | not run | ❌ capped: 53 calls, only 7 distinct |

**FX carry: yes, batching solved it.** All three models finished in 2–4 calls, where Claude and GLM previously ran out at 56–63.

**Futures screen: partly.**
- **Claude finished inside the limit**, its first time on this task. **Caveat:** its answer says it did not compute the precious and base metals (except nickel), cattle, hogs or the bond futures, and assumed they ranked below the top 3. The grader checks the top 3, which were right, so it passes, but the answer rests on an unverified assumption. Worth a judge's or reviewer's eye.
- **GLM and ORCIDO1 still capped, and not because of the tool.** No errors and no truncation. GLM mostly made one call at a time, and sent many calls with no symbol, which return the 34-series catalog (8 identical). ORCIDO1 sent bursts of the same call in one reply (46 of its 53 calls repeated earlier ones). The list inputs were available; these models didn't use them well.

So the remaining futures problem is mainly how models use the tool, which is what a benchmark should measure. We recommend **not** raising the 60-message limit on this evidence. Single runs are noisy, so this needs the planned repeated runs.

## 2. ORCIDO1 full pilot (run scope: full pilot, 30 tasks, 1 run)

**23 of 30 pass.** Traces are in `logs/pilot_orchid01/`. Correct: 23; wrong: 7; none sent to a judge. Format: 26 JSON, 3 unclosed fence, 1 no answer.

| Category | Pass |
|---|---|
| Lookup | 6/6 |
| Trap | 3/3 |
| Decline | 3/3 |
| Calculation | 8/11 |
| Analysis | 3/4 |
| Screen | **0/3** |

**The seven failures:** six are finished answers with wrong numbers and one is capped.
- `hf-quant-0002` beta 0.56 vs 0.519;
- `wm-advisor-0002` Sharpe 1.09 vs 0.903;
- `wm-advisor-0005` 5-year fund returns wrong;
- `hf-quant-0004` momentum screen 3 of 10;
- `pe-assoc-0003` leverage screen 4 of 10;
- `hf-quant-0005` futures screen ranked OJ first at +47.6% (gold: HO, +122%);
- `hf-pm-0006` exposure report capped at 60 messages after 28 distinct calls.

**Repeat behaviour:** in this pilot, where tools worked, identical retries were rare (at most 3 of the same call). The long loops in the broken-tool test appeared when tools failed.

**Not comparable with the 23 Oct pilot.** Claude's 26/30 and GLM's 22/30 ran before the tool fixes and list inputs; ORCIDO1 ran after them. **Don't read 23 vs 26 vs 22 as a ranking.** A like-for-like comparison needs all models re-run on the current tools, with repeated runs. These ORCIDO1 figures are from the automatic grader; no human has checked them.
