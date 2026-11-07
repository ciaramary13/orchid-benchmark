# Re-run: GLM on the two stock screens after the list-as-text fix, 4 Nov

**Run scope: targeted re-run** (2 tasks, GLM-5.3 only, 1 run each). Not a full pilot.

**What changed since the 2 Nov re-run:** Ciara's PR #16. Tools now accept a list sent as JSON text (`'["126554", "001045"]'`), which is how GLM sends id lists. On 2 Nov both screens capped because those batch calls failed. Run on `main` at `d56a37d`, the 60-message limit, and the 64 KB display limit. Traces are in `logs/rerun_glm_lists/`. Cost: about **$1.90** (the OpenRouter key is at $20.94 of $50).

| Task | 2 Nov (before #16) | 4 Nov (after #16) |
|---|---|---|
| hf-quant-0004 momentum screen (500 stocks) | ❌ capped: id list sent as text, fell back to 50 single-company calls | ❌ **finished, 9 of 10**: 13 distinct calls, 0 errors, 22 messages. Batch calls worked |
| pe-assoc-0003 leverage screen (~400 companies) | ❌ capped: id list as text, then 61 batch attempts | ❌ **capped, new failure**: one reply with **4,609 tool calls**, 4,607 of them the identical `get_index_members(date=2022-12-31)` |

## What it shows
1. **The list-as-text fix works.** On the momentum screen GLM batched 500 companies' returns in 8 calls and finished well inside the limit. Its 9/10 is now a model error, like Claude's 9/10 on 30 Oct: the tools are no longer the bottleneck there.
2. **The leverage screen failed in a new way: a runaway reply.**
   - GLM's first reply ran to its 131,072-token output cap and contained 4,609 parallel tool calls.
   - Only 3 of those calls were distinct; one even had a broken date, `"urls-500`.
   - Inspect executed every call before applying the message limit, so the run took 39 minutes and ended with no answer.
   - This is degenerate repetition by the model, not a tool error: every call succeeded.
3. **A harness guard would contain it (proposal, not done; needs agreement).** One or both of:
   - cap the tool calls run per reply (e.g. the first 20, with a note that the rest were skipped);
   - set a lower output-token limit per reply.

   Either would turn a 39-minute stall into one wasted message. Same spirit as ORCIDO1's identical retries in the broken-tool test.
4. **Single runs are noisy for GLM.** This task has now failed three different ways in three runs.
