# LLM judges: proposal (C5)
*Ciara, 2 Nov 2026. For Andrea to approve or amend. Builds on Prof. Robbins's advice (30 Oct) and the format proposal (J8).*

## What the judges grade
Correctness stays with the deterministic grader (one JSON answer, checked field by field against gold). The judges grade only what code can't check:

| Part (Andrea's three) | What the judge checks | Which answers |
|---|---|---|
| **Grounding** | Every number in the answer comes from a tool result in the trace, not from memory. | All answers |
| **Process** | The task's own judge criterion, e.g. "corrects the false premise", "doesn't reveal the 23 Aug result", "says Q2 2026 is after the data ends". | The 7 tasks with a single judge criterion |
| **Written quality** | The task's rubric (points per criterion, some negative). | The 4 analysis tasks with rubrics |
| **Correctness, fallback** | Whether the answer is right from the text, when the JSON block is missing (recorded as a format failure, per J8). | Answers with no JSON block |

## Rubric format
- **Yes/no questions, not 1–10 scores.** Each criterion is a separate question with a one-line quote from the answer or trace as evidence. Binary checks with evidence are easier for judges to agree on, and easier for us to audit, than a holistic score.
- **The criteria already exist** in each task file (`rubric`, and `judge` in `harness/specs.py`). Grounding is one shared question for every task.
- **What a judge sees:** the question, pass rule, gold answer, the tool calls *with their results* (needed for grounding), and the final answer. It never sees which model wrote it. Temperature 0.
- **Output:** one JSON object per answer: `{criterion: {"met": true/false, "evidence": "…"}}`. A rubric score is the sum of the points for criteria met.

## Which judges
**Three judges from three providers, none from a family being tested.** One script; switching a judge is a change of model name, URL and key (Prof. Robbins's point), so the final three can be picked once the model list is fixed.

Starting pool, all free or already paid for:

| Judge | Access | Cost | Use only if… |
|---|---|---|---|
| OpenAI GPT | Codex SDK, "Sign in with ChatGPT" (Ciara's Plus plan) | already paid | GPT is not a tested model |
| Meta Llama | Groq free tier | free | Llama is not tested |
| Alibaba Qwen | Groq free tier | free | Qwen is not tested |
| Google Gemini | Orchid's OpenRouter key | small, per token, but from the same budget as testing | Gemini is not tested |

Excluded now: Anthropic (Claude) and Zhipu (GLM), which are tested. **ORCIDO1:** we need to know which model family it's built on, so we don't pick a judge from the same one.

## Combining the three
- **Majority vote on each yes/no question.** Three judges means no ties.
- A rubric score is computed from the majority-voted criteria.
- **Any 2–1 split that changes the outcome** (pass/fail, or a rubric score crossing 7/10) is flagged and goes to a human.
- We report each judge's agreement with the majority, so a judge that drifts shows up.

## Test before scaling (Prof. Robbins: test queries first)
1. **Pilot traces first:** run all three judges on the 60 pilot traces, about 180 calls. That fits a Plus plan and Groq's free tier, so we'll learn the real limits cheaply.
2. **Compare with the hand grades:** Ciara's blind grades, plus James's sample (B2) once it's done. Target **Cohen's κ ≥ 0.8** per judge and for the majority vote, as the Project Guide asks. A judge below that is replaced, not tuned until it passes.
3. **Grounding check with known answers:** use the broken-tool runs (C3). Any number given there can't have come from a tool, so a working grounding judge must flag every such answer.
4. **Then scale** to the full run (about 6,000–7,500 judge calls). If the plan or free tier limits slow us down, the same script can move a judge to per-token billing through OpenRouter.

**Caveat:** only 11 of the 30 tasks (22 of the 60 traces) have a judge criterion or rubric, and the hand grades are overall pass/fail rather than per criterion, so κ on them is noisy. The guide's full check (about 100 traces, tune on half, report on the other half) needs traces from the next run, and we'll add them then.

## For Andrea to decide
1. Is the pool rule (three providers, none tested) and the majority vote OK?
2. Will GPT, Gemini, Llama or Qwen be among the tested models? That decides which judges stay.
3. Which model family is ORCIDO1 based on?
4. **Our suggestion:** the ChatGPT Plus plan for the 60-trace test only, and an OpenAI API key for the final runs, because a personal plan can't pin an exact model version. Is that OK?
5. Judging the full run on the OpenRouter key spends the same $50 budget as testing. Can the limit be raised (it's also in the B4 budget question)?
