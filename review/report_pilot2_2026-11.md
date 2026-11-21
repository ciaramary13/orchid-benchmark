---
title: "Orchid Finance Benchmark: Pilot 2 Report"
subtitle: "30 tasks × 4 models × 3 runs: results, failures, verification and next steps"
author: "James Huang and Ciara Wacker, Fordham MSQF capstone, for Orchid"
date: "November 2026 · DRAFT"
---

> **Draft status (21 Nov).** Sections marked *[Ciara, to add]* are Ciara's and are still being written. Results are **automatic grades** unless labelled **hand-checked**. Every result names its scope: **full pilot** (360 runs), **judge-validation sample** (20 answers), or **failure-review subset** (failed runs only).

# 1. Executive summary

*[Draft by James; Ciara to edit.]*

- **What we ran (full pilot):** four models (GPT-6.1 Sol, Claude Sonnet 5.5, GLM-5.3 and Orchid's ORCIDO1) on the same 30 investment-research tasks, **three runs each, 360 runs**. Tools, prompts, limits and grading were identical. It cost **\$45.16** on OpenRouter for the three external models; ORCIDO1 ran on Orchid's API.
- **Results:** the share of single runs passing (pass@1) was **96% for GPT, 84% for Claude, 82% for GLM and 80% for ORCIDO1** on the automatic grader. Claude often left out the required JSON answer block. Once the task authors **hand-checked** those runs, Claude is at **92%** and GLM at **83%**. **All four 95% intervals overlap, so this pilot does not rank the models.**
- **Where models are strong:** every model caught every trap question and declined every question the data cannot answer, in every run.
- **Where they fail:** screens (ranking hundreds of companies or 34 futures series) are hardest for every model. Across all 30 tasks, the most common first failure is **arithmetic**: the model finds the right data, then computes by hand and slips.
- **Consistency matters:** tasks passed in all three runs range from **18 to 27 of 30** across models, so single runs would mislead.
- **Infrastructure:** two of GLM's 13 OpenRouter providers (Decart, InferenceNet) dropped tool-call arguments. That caused **3 failed GLM runs** that were not the model's fault.
- **Verification:** deterministic graders check every answer. The task authors hand-reviewed every failed run, and the AI-judge panel (Gemini, Kimi, Qwen) has been validated on a sample *[Ciara: summary line]*.
- **Next:** with judge validation complete and the budget agreed, expand towards **120–150 tasks**. The estimated cost is **\$300–406** (section 9).

# 2. What the benchmark measures

**Purpose.** An independent, university-built benchmark of how well AI agents do realistic investment-research work: the questions an analyst, portfolio manager, private-equity associate or wealth adviser would ask.

**A task** is a question with an **as-of date** (the "today" of the question) and a **gold answer** computed by a script from the data, never typed by hand. Every task was blind-reviewed by the student who did not write it. The 30 pilot tasks are:

| Category | Tasks | What it tests | Example |
|---|---|---|---|
| Lookup | 6 | The right figure from the right source | EUR/USD on 30 Dec 2022, in USD per euro (the data stores EUR per USD) |
| Calculation | 11 | Chaining tools and computing | NVDA's 2023 total return; Apple's 2015–19 Sharpe ratio |
| Screen | 3 | Filtering or ranking many items without look-ahead | Top 10 S&P 500 names by 12-1 momentum at end-2019 |
| Analysis | 4 | Judgment and synthesis, scored by rubric | Gross, net and beta-adjusted exposure of a \$100m long/short book |
| Trap | 3 | False premise, unit trick, ambiguous name | "Why did MSFT revenue fall in FY2023?" (it rose) |
| Decline | 3 | Knowing the data's limits | "Where will NVDA close next Friday?" |

**How a run works.**

1. The model acts as an **agent**: it calls tools to look up data, reads the results and repeats.
2. **The tools** (company search, fundamentals, prices, index members, factors, analyst estimates, yields, FX, futures, funds) read only a **frozen snapshot** of licensed WRDS and public data, 2008–2025.
3. **Look-ahead protection** is built in at two levels. The tools refuse data not yet public on the as-of date, using real announcement dates for company results and a 60-day lag for 13F holdings. The harness also caps any later date the agent asks for.
4. Values come back **as stored, with units**, so a model that doesn't read units makes the same mistakes a careless analyst would.
5. Every run is saved as a **trace**: every message, tool call, result and the final answer.

# 3. How pilot 2 was run

| Setting (identical for every model) | Value |
|---|---|
| Models | GPT-6.1 Sol, Claude Sonnet 5.5, GLM-5.3 (through OpenRouter); ORCIDO1 (Orchid's API) |
| Runs | 30 tasks × 3 runs = 90 per model, **360 in total** |
| Limits | 60 messages; 64 KB tool output shown to the model; 40 minutes per task |
| Temperature | each provider's default |
| Tool definitions | non-strict, for every model (OpenAI rejects strict definitions with optional arguments) |
| Answer format | a short explanation, then one JSON block with named fields |
| Code | ORCIDO1 and GLM at commit `47ff783`, Claude and GPT at `fb19c3c`. The run code is identical in both |

**Things that happened while running, all resolved:**

- **GPT rejected every tool at first.** Our framework (Inspect) sends tool definitions in OpenAI's "strict" mode by default, which forbids optional arguments. We switched to non-strict definitions **for all four models**, so the tools stay identical.
- **Two credit stops.** OpenRouter refuses new requests when the account balance is low and several requests are in flight, which stopped GLM and Claude partway. After Orchid added credit, **only the unfinished runs were redone**; nothing ran twice.

**Cost:**

| Item | Cost |
|---|---|
| Claude Sonnet 5.5, 90 runs | about \$32 |
| GPT-6.1 Sol, 90 runs | about \$10 |
| GLM-5.3, 90 runs | about \$4 |
| **Total on OpenRouter** (actual spend, including interrupted attempts) | **\$45.16** |
| ORCIDO1, 90 runs | Orchid's API (25.9m input and 0.6m output tokens) |

The per-model split is estimated from tokens × list price; the total is the key's actual spend.

# 4. Results

## 4.1 Headline (full pilot)

![Pass rate per model, with 95% intervals: automatic (hollow) and hand-checked (filled)](figures/pass_rates.png){ width=95% }

| Model | pass@1, automatic (95% CI) | pass@1, hand-checked | pass@3 (≥1 of 3) | ≥ 2 of 3 | pass^3 (all 3) |
|---|---|---|---|---|---|
| GPT-6.1 Sol | 96% (90–100), 86/90 | 96%, 86/90 | 30/30 | 29/30 | 27/30 |
| Claude Sonnet 5.5 | 84% (75–94), 76/90 | **92% (85–99), 83/90** | 29 → 30 | 27 → 28 | 20 → 25 |
| GLM-5.3 | 82% (74–91), 74/90 | 83% (75–92), 75/90 | 30 | 26 | 18 → 19 |
| ORCIDO1 | 80% (68–92), 72/90 | 80%, 72/90 | 27 | 24 | 21 |

**Definitions:**

- **pass@1** is the share of single runs passing, with a 95% interval across tasks.
- **pass@3** counts tasks passed in at least one of 3 runs; **pass^3** counts tasks passed in all 3.
- **Hand-checked** counts as passes the no-JSON runs that the task authors found correct: 7 of Claude's 11 and GLM's 1. Arrows show automatic → hand-checked where they differ.

**How to read it:** with 30 tasks, **all four intervals overlap; this is not a ranking.**

## 4.2 By category (full pilot, automatic)

![Pass rate by task category](figures/categories.png){ width=95% }

| Category (tasks) | GPT | Claude | GLM | ORCIDO1 |
|---|---|---|---|---|
| Lookup (6) | 100% | 94% | 94% | 100% |
| Calculation (11) | 97% | 91% | 73% | 82% |
| **Screen (3)** | 67% | 33% | 44% | **11%** |
| Analysis (4) | 100% | 75% | 92% | 67% |
| Trap (3) | 100% | 100% | 100% | 100% |
| Decline (3) | 100% | 89%* | 100% | 100% |

\* Claude's one decline miss is a missing JSON block, not a wrong answer.

## 4.3 Consistency across the three runs (full pilot, automatic)

![How many of each task's 3 runs passed](figures/consistency.png){ width=95% }

**Tasks whose result changed between runs:** GLM 12, Claude 9, ORCIDO1 6, GPT 3.

## 4.4 Correctness and format (full pilot, per run, automatic)

| Model | Correct | Wrong | No JSON block (hand-checked) | Ran out of messages |
|---|---|---|---|---|
| GPT | 86 | 4 | 0 | 0 |
| Claude | 76 | 3 | 11 (7 right) | 1 |
| GLM | 74 | 15 | 1 (right) | 4 |
| ORCIDO1 | 72 | 18 | 0 | 6 |

**Claude's missing JSON blocks:**

- They **rose across its three runs: 1, 3 and 7.**
- Every Claude call was served by one provider, so this is not a provider switch. The cause is unknown.
- We kept the prompt fixed for comparability and report format separately.

# 5. Why runs failed (failure-review subset)

Each author reviewed every failed run on their own 15 tasks: **52 failed runs** in total. For each, we read the trace and recorded the cause of the first failure (model, tool, API or harness).

![First failure in each failed run, all 30 tasks](figures/failure_causes.png){ width=95% }

**Overall:**

- **49 of 52 were the model's failure.**
- **3 were caused by the API provider** (section 6).
- **None were caused by our tools or harness.**
- Claude's "format only" runs are the no-JSON answers. Most had the right numbers (section 4.4).

## 5.1 James's 15 tasks: 28 failed runs

| First failure | GPT | Claude | GLM | ORCIDO1 |
|---|---|---|---|---|
| Arithmetic | 1 | 2 | 5 | 2 |
| Wrong method / tool arguments | – | 2 | 1 | 4 |
| Ran out of messages | – | – | – | 3 |
| Wrong period | – | – | 1 | – |
| Format only (numbers right, no JSON) | – | 5 | – | – |
| API provider dropped arguments | – | – | 2 | – |
| **Total** | **1** | **9** | **9** | **9** |

**Hardest tasks:**

- **`hf-quant-0004`, the momentum screen** (top 10 S&P 500 names by 12-1 momentum at end-2019). It had the most failures of any task: 9 of 12 runs.
  - Models ranked by hand and slipped at the edges: GPT put AMAT above COTY at 10th place (80.1% vs 83.8%).
  - ORCIDO1 mishandled stocks with less than a year of history and got 7–8 of 10.
- **`pe-assoc-0003`, the leverage screen** (10 most levered non-financials, financials excluded by industry code on the date). The financial-sector rule tripped models both ways:
  - Claude wrongly excluded the tower REIT SBA Communications, which is not financial by its code on the date;
  - ORCIDO1 guessed financials by company name;
  - GLM kept REITs that should have been excluded (UDR, VICI).
- **`hf-pm-0006`, the exposure report** (a \$100m long/short book: gross, net and beta-adjusted net). ORCIDO1 ran out of messages in all 3 runs, fetching prices one company at a time. GLM's one failure was a provider fault (section 6).
- **Arithmetic slips on calculation tasks:**
  - GLM compounded NVDA's 2023 monthly returns to 235.6% instead of 239.0%;
  - GLM mis-measured META's 3-day move by starting a day late;
  - ORCIDO1 compounded the five-year returns of a mutual fund (AGTHX) to 7.8% instead of 15.0%.

## 5.2 Ciara's 15 tasks: 24 failed runs

*[Ciara, to add or revise (C4). Draft from her PR #26 follows.]*

| First failure | GPT | Claude | GLM | ORCIDO1 |
|---|---|---|---|---|
| Arithmetic | 1 | – | 4 | 4 |
| Wrong method / tool arguments | – | – | – | 3 |
| Gave up or looped (ran out of messages) | – | 1 | 1 | 2 |
| Declined a task that has an answer | 2 | – | – | – |
| Defensible reading, graded wrong | – | 1 | – | – |
| Format only (no JSON; numbers right) | – | 3 | 1 | – |
| API provider dropped the tool arguments | – | – | 1 | – |
| **Total** | **3** | **5** | **7** | **9** |

- **Arithmetic is the main failure, because models compute by hand.** On the gold-futures roll (`hf-quant-0003`), every failing model except ORCIDO1 found the right contracts, roll dates and settlements, then multiplied the seven ratios wrong (GLM 28.8% and 31.7%, GPT 22.90% against 22.78%). KO's beta and Apple's Sharpe failed the same way: right data, hand-computed regression or standard deviation off.
- **The 34-series futures screen (`hf-quant-0005`) is the hardest task:** 9 of the 24 failures.
  - Four runs ran out of messages working series by series.
  - GPT declined twice, once over the LME nickel trading halt in March 2022.
  - ORCIDO1 approximated and ranked soybeans first.
- **One possible task ambiguity:** in `wm-advisor-0004`, Claude left the wash-sale-blocked lot out of the total (\$209,503.50) and gave the gold figure (\$219,583.50) as the alternative.

# 6. Infrastructure issue: an API provider dropping arguments

OpenRouter routes each request to one of several providers hosting the same model. For GLM-5.3 it used 13. **Two of them sometimes returned tool calls with arguments missing** (null), although the model had written them:

| Provider | GLM runs | Tool calls | Calls with missing arguments |
|---|---|---|---|
| Decart | 12 | 129 | **91** (mostly dates) |
| InferenceNet | 11 | 105 | **28** (all in one run; company ids) |
| 11 other providers | 67 | 382 | 0 |

**The evidence:**

- In one Decart run, GLM wrote "I need explicit date strings, retrying with proper dates", and the dates still arrived null. The nulls were already present in OpenRouter's raw response.
- Many affected runs still passed, because the tools fall back to sensible defaults.
- **Three failed runs** are attributed to the provider: GLM `hf-quant-0002` run 3, `hf-pm-0006` run 3 and, likely, `hf-quant-0004` run 3.
- Ciara found the issue; James confirmed it on his tasks.

**For the full run:** pin GLM to providers that pass a tool-argument check, or exclude Decart and InferenceNet, and record the provider of every call.

# 7. How verification works

## 7.1 Deterministic graders (every run)

**How a run is graded:**

1. The grader reads **one** answer: the last JSON block. Listing many candidate numbers can't pass.
2. `can_answer` must be right. Ordinary tasks need `true`. Decline tasks need `false`, a reason of at least 20 characters, and **no** invented value.
3. Each field is checked against the gold with the task's tolerance:
   - numbers, within an absolute or relative tolerance (units matter: "3.48%" passes, 0.0348 fails where percent was asked);
   - exact values;
   - sets, e.g. at least 8 of 10 tickers;
   - required keywords or items, e.g. the wash-sale lot.
4. **Correctness and format are reported separately**, as agreed with Orchid. An answer with no JSON block is a format failure, and its correctness is checked by a person (this pilot) or a judge (at scale). A run that ran out of messages counts as wrong.

**How the graders are tested** (automated, 163 tests):

- the reference answer passes every task;
- empty, refusing, "list every number" and 10%-off answers fail every task.

**Agreement with blind human grades:** 59/60 on the first pilot (κ 0.95), and 29/30 between the two students (κ 0.89).

**Not covered by deterministic code:**

- whether the **right evidence** was used in the trace;
- **grounding** (every number traceable to a tool result);
- **written quality**.

The AI judges cover these (7.2).

## 7.2 Human checks and AI judges

*[Ciara, to add (C5): what the judges check (grounding, process, rubric, the missing-JSON correctness check) and what humans checked.]*

# 8. Judge validation (judge-validation sample)

*[Ciara, to add (C1–C3):*

- *planted numbers 10/10 for all six judge models, and 0 false alarms on 20 broken-tool runs;*
- *61/64 per-question agreement (κ about 0.8);*
- *process scoring 13/14 but κ 0, and why;*
- *rubric agreement 0.76;*
- *Kimi Reserve's three missed grounding failures and the proposed remedy;*
- *the process-scoring check on pilot-2 traces;*
- *the recommended panel: Gemini, Kimi, Qwen.]*

# 9. Next steps and conditions for expansion

*[Draft by James; Ciara to edit.]*

**Proposed next stage:** expand from 30 to **120–150 tasks**. This is the Project Guide's target, and it narrows the intervals enough to separate models. The new tasks would be harder and multi-step, drawn from real industry workflows, with more wealth-management and private-equity work. Every task keeps a scripted gold answer and blind review.

**Estimated cost** for 120–150 tasks, before any run:

| Component | Estimate |
|---|---|
| Three OpenRouter models (Claude, GPT, GLM), 3 runs each | \$180–226 |
| AI judging (three judges) | \$120–180 |
| **Total** | **\$300–406** |

**Assumptions:**

- cost per task as measured in pilot 2 (\$45.16 for 30 tasks × 3 models × 3 runs);
- OpenRouter list prices on 19 Nov;
- ORCIDO1 on Orchid's API, not included.

**Not included:** re-runs after failures; development and test runs; price changes; any additional model; harder tasks costing more per run than pilot 2.

**Before scaling:**

1. Complete judge validation: process scoring and the reserve-judge grounding gap (section 8).
2. Pin GLM's providers (section 6).
3. Agree the headline metric. We suggest pass@1 with its interval, reported alongside pass@3, ≥ 2 of 3 and pass^3.
4. Agree the model lineup and budget.

**Decisions we need from Orchid:**

- the budget and access for the next stage;
- the model lineup;
- approval of the judge panel;
- the headline metric.

# Appendix: files (private repository `ciaramary13/orchid-benchmark`)

| What | Where |
|---|---|
| Run configuration, run log, costs | `review/run_config_2026-11.md` |
| Full results tables; one row per run | `review/pilot2_summary.md`; `review/pilot2_runs.csv` |
| Traces (one log per model, 90 runs each) | `logs/pilot2/` (open with `inspect view`) |
| Failure reviews | `review/failure_review_james_<model>.csv`; `review/failure_review_ciara_<model>.csv` |
| Charts, and the code that draws them | `review/figures/`; `harness/report_charts.py` |
| Repeated-run summary code | `harness/repeat_report.py` |
| Judge proposal, judge validation | `review/judge_proposal_2026-11-02.md`; *[Ciara]* |
