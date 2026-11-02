# System prompt review (J6)

**Rule from the task split:** change the prompt only where the capped-run evidence (J5, `review/capped_runs_2026-10-29.md`) points to it.

| Guidance Andrea asked about | Evidence from J5 | Change? |
|---|---|---|
| When to stop | No capped run wandered; every one was either progressing (distinct, successful calls) or stuck in an error loop | **No change** |
| What to do after a tool error | GLM repeated a failing call 24 and 78 times (missing dates; dates in extra quotes), getting the same BAD_INPUT each time | **Added** |
| Never invent a number | Already in the prompt ("must not use figures from memory… say so instead of guessing"); no run in the pilot answered without tools | **No change** (Ciara's broken-tool test, C3, will test it directly) |
| What to do with a truncated result | Six runs lost data to truncation; GLM explicitly worked around "the truncated member list" | **Added**, alongside the harness fix below |

## The added text
> If a tool returns an error, read its message and change the call; don't send a call that already failed again. Dates are plain YYYY-MM-DD, with no extra quote marks. If a result says it was too long and was truncated, ask for less at a time (fewer ids, fields or dates) rather than guessing what was cut.

The rest of the prompt is unchanged: role, today's date, tools only, read the units, nothing after today, no figures from memory, say so if the data can't answer, and the answer format.

## The harness change that goes with it
- **What:** the display limit on a single tool result goes from Inspect's default **16 KB** to **64 KB** (`MAX_TOOL_OUTPUT` in `harness/pilot.py`). That fits every result seen in the pilot: the full S&P 500 member list (53 KB), the largest fundamentals batch (64 KB) and the futures contract lists (≤ 31 KB).
- **Cost:** large results now reach the agent, so each one costs more tokens. Making the tool outputs themselves smaller is the lasting fix, and that's Ciara's call (C4).

## Before and after
Results of re-running the capped and failed tasks with both changes are in `review/rerun_j7_2026-10-29.md`.
