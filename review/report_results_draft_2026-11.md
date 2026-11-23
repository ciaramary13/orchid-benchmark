# Pilot 2 results report: James's sections (J7 draft)

*Draft for B4. Ciara's sections are marked as placeholders below. All numbers are from `review/pilot2_summary.md` and `review/pilot2_runs.csv`; failure tags are from the authors' reviews.*

## 1. What was run

- **Scope:** the 30 pilot tasks × 4 models × 3 runs = **360 runs**, approved by Andrea on 10 Nov.
- **Same setup for every model:** the same tools, tasks, prompt, 60-message limit, 64 KB display limit and 40-minute limit per task, with each provider's default temperature.
- **Commits:** ORCIDO1 and GLM ran at `47ff783`; Claude and GPT at `fb19c3c`. The two commits differ only in a summary script and the one-question runner, neither used by the runs. Details in the config note.
- **Models:** Claude Sonnet 5.5, GPT-6.1 Sol and GLM-5.3 through OpenRouter; ORCIDO1 through Orchid's API.
- **Full configuration:** `review/run_config_2026-11.md`.
- **Grading:** everything below is the **automatic grader only**. Judge and human checks come later (section 6).
- **Not comparable with earlier results:** the October pilot (Claude 26/30, GLM 22/30) and the 9 Nov ORCIDO1 run (23/30) used earlier tool versions or a single run.

## 2. Headline results: automatic and hand-checked

The automatic grader fails any answer without its JSON block. The task authors hand-checked the 12 finished runs that had no JSON block (11 Claude, 1 GLM) and marked correct the ones whose numbers were right. The hand-checked column counts those as passes. Every other run is the same in both columns.

| Model | pass@1, automatic (95% CI) | pass@1, hand-checked (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (all 3) |
|---|---|---|---|---|---|
| GPT-6.1 Sol | 96% (90–100%), 86/90 | 96% (90–100%), 86/90 | 30/30 | 29/30 | 27/30 |
| Claude Sonnet 5.5 | 84% (75–94%), 76/90 | **92% (85–99%), 83/90** | 29 → 30/30 | 27 → 28/30 | 20 → 25/30 |
| GLM-5.3 | 82% (74–91%), 74/90 | 83% (75–92%), 75/90 | 30/30 | 26/30 | 18 → 19/30 |
| ORCIDO1 | 80% (68–92%), 72/90 | 80% (68–92%), 72/90 | 27/30 | 24/30 | 21/30 |

*Arrows show automatic → hand-checked where they differ.*

**How to read it:**
- **The pilot does not rank the models.** With 30 tasks, all four intervals overlap one another.
- **Claude gains most from the hand-check.** It produced the right numbers but left out the required format in 7 of its 11 no-JSON runs.
- **Three runs matter:** every model passes fewer tasks in all three runs than its single-run rate suggests. GLM changed result on 12 tasks, Claude on 9, ORCIDO1 on 6 and GPT on 3 (automatic grades).

## 3. By category (pass@1, automatic grades)

| Category (tasks) | GPT-6.1 Sol | Claude Sonnet 5.5 | GLM-5.3 | ORCIDO1 |
|---|---|---|---|---|
| Lookup (6) | 100% | 94% | 94% | 100% |
| Calculation (11) | 97% | 91% | 73% | 82% |
| Screen (3) | 67% | 33% | 44% | **11%** |
| Analysis (4) | 100% | 75% | 92% | 67% |
| Trap (3) | 100% | 100% | 100% | 100% |
| Decline (3) | 100% | 89% | 100% | 100% |

- **Screens are the hardest category for every model.** These tasks rank hundreds of companies or 34 futures series.
- **Traps were handled by every model in every run:** false premises, unit tricks and ambiguous names.
- **Declines were handled in every run** on substance. The one Claude miss (`hf-pm-0009`, run 3) is a missing JSON block, not a wrong answer.

## 4. Correctness and format (per run)

| Model | Correct | Wrong | No JSON block (correctness left to a judge) | Capped at 60 messages |
|---|---|---|---|---|
| GPT-6.1 Sol | 86 | 4 | 0 | 0 |
| Claude Sonnet 5.5 | 76 | 3 | **11** | 1 |
| GLM-5.3 | 74 | 15 | 1 | 4 |
| ORCIDO1 | 72 | 18 | 0 | 6 |

- **Claude's main weakness here is format, not substance.** In 11 finished runs it left out the required JSON block. The task authors hand-checked all 11:
  - **8 on James's tasks:** 5 correct, 3 wrong;
  - **3 on Ciara's tasks:** 2 correct, and 1 short of the rubric (`hf-pm-0007`, 6/10).

  That's 7 correct and 4 not. GLM's one no-JSON run (`hf-pm-0002`) was correct. The judges' correctness check will be compared with these hand-checks.
- **ORCIDO1 ran out of messages most often:** 6 runs, mostly working through companies one at a time.

## 5. Why runs failed

**On James's 15 tasks:** 28 failed runs, each reviewed by hand. Every one was the **model's** failure; none came from a tool, the API or the harness.

| First failure | GPT | Claude | GLM | ORCIDO1 |
|---|---|---|---|---|
| Arithmetic | 1 | 2 | 5 | 2 |
| Wrong method / tool arguments | – | 2 | 2 | 4 |
| Gave up or looped (ran out of messages) | – | – | 1 | 3 |
| Wrong period | – | – | 1 | – |
| Format only (no JSON; numbers right) | – | 5 | – | – |
| **Total** | **1** | **9** | **9** | **9** |

**Typical examples:**
- **Screens:** models ranked by hand and slipped at the edges. GPT ranked AMAT over COTY at 10th place. ORCIDO1 mishandled stocks with less than a year of history. On the leverage screen, the financial-sector rule tripped models both ways: Claude wrongly excluded the tower REIT SBAC (its industry code on the date isn't financial), ORCIDO1 guessed financials by name instead of checking codes, and GLM kept REITs that should have been excluded (UDR, VICI).
- **Arithmetic:** GLM mis-compounded monthly returns, e.g. NVDA 2023 at 235.6% instead of 239.0%.
- **Loops:** ORCIDO1 fetched prices one company at a time until it ran out of messages.

**On Ciara's 15 tasks:** 24 failed runs, each reviewed by hand (`review/failure_review_ciara_<model>.csv`). 23 were the **model's** failure; **one came from the API provider** (below). None came from a tool or the harness.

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

**Typical examples:**
- **Arithmetic is the main failure, because models compute by hand.** On the gold-futures roll (`hf-quant-0003`) every failing model except ORCIDO1 found the right contracts, roll dates and settlements, then multiplied the seven ratios wrong (GLM 28.8% and 31.7%, GPT 22.90% against 22.78%). KO's beta and Apple's Sharpe failed the same way: right data, hand-computed regression or standard deviation off.
- **The 34-series futures screen (`hf-quant-0005`) is the hardest task:** 9 of the 24 failures. Four runs ran out of messages working series by series, GPT declined twice (once over the LME nickel trading halt in March 2022), and ORCIDO1 approximated and ranked soybeans first.
- **A provider fault, not the model:** in GLM's `hf-quant-0002` run 3, all 27 `get_prices` calls arrived with null dates although the model's reasoning wrote them, and OpenRouter's raw response already had the nulls. Every GLM run with null-date calls (7 runs, 5 still passed) was served by one provider (Decart); no other provider did this. GLM's `hf-pm-0006` run 3 loop on James's tasks is one of them (21 null-date calls), so it may be the provider's fault too.
- **One possible task ambiguity:** in `wm-advisor-0004` Claude left the wash-sale-blocked lot out of the total ($209,503.50) and gave the gold figure ($219,583.50) as the alternative. The rubric judge should decide it; the question could say whether blocked lots count.

## 6. Judge and human review

*[placeholder: Ciara's judge-validation status and results, C2/C5]*

## 7. Anything unusual

- **GPT needed one setting change.** OpenAI rejected Inspect's default "strict" tool definitions (optional arguments), so every GPT call failed. All four models now run with the same non-strict definitions, so the tools are identical.
- **Two runs were interrupted by OpenRouter credit limits.** When the account ran low, OpenRouter refused requests while several were in flight, which stopped GLM and Claude partway. Only the unfinished runs were redone after Andrea added credit; no result was lost or run twice.
- **ORCIDO1 after its API update:** the harness works with it. In a pre-run check it made a small arithmetic slip (1 ÷ 0.9342 given as 1.0693 instead of 1.0704).
- **One GLM run produced a degenerate loop** of empty output before running out of messages (`hf-pm-0006`, run 3).
- **Claude's missing JSON blocks rose across its runs:** 1, 3 and 7 finished runs in runs 1, 2 and 3. OpenRouter served every Claude call from one provider (Claude Platform on AWS), so this isn't a provider switch. The cause is unknown; repeated runs on a later day would show whether it persists.
- **Every log is marked "dirty"** because an untracked editor-settings folder sits in the repository. No file that affects a run was uncommitted (config note).

## 8. Cost

| | Cost |
|---|---|
| Claude Sonnet 5.5, 90 runs | about $32 |
| GPT-6.1 Sol, 90 runs | about $10 |
| GLM-5.3, 90 runs | about $4 |
| **Total on the OpenRouter key** | **$45.16** |
| ORCIDO1, 90 runs | Orchid's own API (25.9m input and 0.6m output tokens) |

The per-model split is estimated from tokens × list price. The total is the key's actual spend, including the interrupted attempts.

## 9. Caveats

- **Automatic grades only**, before judges and full human review.
- **The sample is small:** 30 tasks, 3 runs each. Intervals are wide except at the top.
- **The tasks are a pilot set,** not yet the guide's 120–150, with a mix weighted toward hedge-fund work.
- **Model versions are recorded, but OpenRouter may route a model to different providers.**
