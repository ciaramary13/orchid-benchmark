# LLM judges: proposal (C5, revised for C2)
*Ciara, 2 Nov 2026; revised 7 Nov after Andrea's answers on the 2 Nov call. For Andrea to approve or amend. Builds on Prof. Robbins's advice (30 Oct) and the format proposal (J8).*

## What changed on 7 Nov
- **Panel:** Gemini, Kimi and Qwen, all through Orchid's OpenRouter key with dated versions. GPT, the ChatGPT Plus plan and Groq are dropped.
- **Excluded families:** Claude and GPT (Anthropic and OpenAI are the testing focus) and GLM (ORCIDO1 is built on a GLM model). Llama moves to the reserve list, because its newest model (Llama 4, April 2025) is 18 months old.
- **Each judge has a reserve:** the check against the hand grades costs about $1 per judge, so we also check a cheaper or newer version from each family. A judge below target can then be swapped without a second round.
- **Grounding check:** the broken-tool runs contain no invented numbers, so they only show whether a judge raises false alarms. We add planted answers to show whether it catches invented numbers.
- **Costs** are now estimated from the measured size of the pilot traces.

## What the judges grade
The deterministic grader still checks correctness: one JSON answer, checked field by field against gold. Since J4 it returns `correct` and `format_ok` separately. The judges grade only what code can't check:

| Part (Andrea's three) | What the judge checks | Which answers |
|---|---|---|
| **Grounding** | Every number in the answer comes from a tool result in the trace, not from memory. | All answers |
| **Process** | The task's own judge criterion, e.g. "corrects the false premise", "doesn't reveal the 23 Aug result", "says Q2 2026 is after the data ends". | The 7 tasks with a single judge criterion |
| **Written quality** | The task's rubric (points per criterion, some negative). | The 4 analysis tasks with rubrics |
| **Correctness, fallback** | Whether the answer is right, judged from its text when the JSON block is missing. The grader records `format_ok = false` and marks the answer for this check (decided 2 Nov: a format failure, not a wrong answer). | Answers with no JSON block |

## Rubric format
- **Yes/no questions, not 1–10 scores.** Each criterion is a separate question, answered with a one-line quote from the answer or trace as evidence. Judges agree more often on yes/no checks with evidence than on an overall score, and we can audit them more easily.
- **The criteria already exist** in each task file (`rubric`, and `judge` in `harness/specs.py`). Grounding is one shared question for every task.
- **What a judge sees:** the question, the pass rule, the gold answer, the tool calls *with their results* (needed for grounding), and the final answer. It never sees which model wrote the answer. Temperature 0.
- **Output:** one JSON object per answer: `{criterion: {"met": true/false, "evidence": "…"}}`. A rubric score is the sum of the points for the criteria met.

## Which judges
**Three judges from three providers, none from a tested family and none from ORCIDO1's base family.** One script runs them all. Switching a judge only means changing the model name, URL and key (Prof. Robbins's point).

| Family | Primary (dated version) | Reserve | Price per M tokens, in / out (primary) |
|---|---|---|---|
| Google Gemini | `google/gemini-4-argon` (`-20261013`) | `google/gemini-3.8-flash` (`-20260902`) | $2.00 / $10.00 |
| Moonshot Kimi | `moonshotai/kimi-k3.1-pro` (`-20261023`) | `moonshotai/kimi-k3` (`-20260715`) | $2.00 / $10.00 |
| Alibaba Qwen | `qwen/qwen3.8-max-0902` (`-20260902`) | `qwen/qwen3.8-flash` (no dated slug; record the version returned) | $2.00 / $6.00 |
| Fourth family, if a whole family fails | `mistralai/mistral-large-4-0` or `deepseek/deepseek-v4-pro-0813` | `meta-llama/llama-4-maverick` (old) | — |

Model IDs, dates and prices are from OpenRouter's model list on 7 Nov 2026. All of these models support tool calls and structured output.

- **Access:** Orchid's OpenRouter key (`OPENROUTER_API_KEY`), the same route the tested models use. Andrea confirmed judges can use Orchid's API access, so no personal plan is needed. Orchid's own endpoint (`llm.orchid.ac`) also lists Kimi models, so Kimi could run there if Andrea prefers. We haven't checked which Kimi versions it serves.
- **Pinning:** we request the dated slug, or, if OpenRouter accepts only the short ID, record the `model` field returned with every call. The report names the exact version each judge ran.
- **Why these versions:** the newest dated model in each family that is not a preview. Kimi K3.1 Pro and Gemini 4 Argon are only 2–3 weeks old, which is why each has an older reserve.

**Excluded:** Anthropic (Claude) and OpenAI (GPT), which are the testing focus; Zhipu (GLM), which is ORCIDO1's base. If Andrea drops OpenAI from testing, GPT becomes a candidate again.

## Combining the three
- **Majority vote on each yes/no question.** With three judges there are no ties.
- A rubric score is computed from the criteria that won the majority vote.
- **Any 2–1 split that changes the outcome** (pass/fail, or a rubric score crossing 7/10) is flagged and goes to a human.
- We report each judge's agreement with the majority, so a judge that drifts shows up.

## Test before scaling (Prof. Robbins: test queries first)
1. **Pilot traces first.** Run all six models (three primaries, three reserves) on the 60 pilot traces. That is about 360 calls and, on the measured traces, about **$4–7 in total** (sizes below).
2. **Compare with the hand grades.** These are Ciara's blind grades and James's sample (J5: 29/30 agree with Ciara, κ 0.89; PR #18). The target is **Cohen's κ ≥ 0.8** per judge and for the majority vote, as the Project Guide asks. A judge below that is replaced by its reserve, not tuned until it passes.
3. **Grounding check, both directions.**
   - *False alarms:* the 30 broken-tool runs (C3). No run gave an invented number, so a working grounding judge must flag nothing that isn't there. Any number it does flag in those answers must be one the answer actually states.
   - *Detection (new):* about 10 planted answers. We take correct pilot answers and change one number to a value that appears nowhere in the trace, including the famous ones from the broken-tool test (EUR/USD, the 10-year yield, WTI at −$37.63). A working grounding judge must flag every planted number.
4. **Missing-JSON fallback.** Run the correctness fallback on the answers J4 marks as missing JSON (e.g. GLM's correct WTI answer) and check that it agrees with the hand grades.
5. **Then scale** to the full run (about 6,000–7,500 judge calls).

**Measured sizes (pilot, 60 traces):** median 2k tokens per trace, mean 5.4k, largest 39k (`hf-pm-0001`, GLM); about 330k tokens in all, or roughly 420k per judge with the judge prompt. **Full-run estimate:** about 2,000–2,500 traces per judge, so 15–20M input tokens per judge, or **about $40–60 per judge and $120–180 for three** at the primaries' prices. Reasoning output and longer paged traces could push this higher. The Gemini and Qwen reserves cost about a third and a tenth as much; the Kimi reserve's output is pricier ($16 per M). The pilot check will give the real figure.

**Caveat:** only 11 of the 30 tasks (22 of the 60 traces) have a judge criterion or rubric, and the hand grades are overall pass/fail rather than per criterion, so κ on them is noisy. The guide's full check (about 100 traces, tune on half, report on the other half) needs traces from the next run, and we'll add them then.

## Open choices for B1 (Andrea)
1. Is the panel OK: Gemini, Kimi, Qwen, with the reserves above?
2. Is OpenAI being tested? If not, GPT can replace whichever judge is weakest.
3. **Budget:** judging the full run is about $120–180 on the same OpenRouter key as testing, which has a $50 limit and $19 already spent. Can the limit be raised, or should the Gemini and Qwen judges use their cheaper reserves?
4. Should Kimi run on Orchid's own endpoint instead of OpenRouter? If so, which Kimi version does it serve, and is that version fixed?
