# December expansion: run configuration and cost

**Scope (Andrea, 1 Dec):** 60 new tasks × 4 models × 3 runs = **720 runs**, combined with pilot 2's 360 runs (30 tasks, reused, not rerun) for **90 tasks and 1,080 runs**. The budget agreed was about $150–160. James wrote 31 tasks (equity research, wealth management), Ciara 29 (hedge funds, private equity), and each blind-reviewed the other's.

## Models and settings

Same four models, tools, prompt and limits as pilot 2 (`review/run_config_2026-11.md`), so the two sets can be combined.

| Model | Inspect model name | Access |
|---|---|---|
| GPT-6.1 Sol | `openrouter/openai/gpt-6.1-sol` | OpenRouter (Orchid's key) |
| Claude Sonnet 5.5 | `openrouter/anthropic/claude-sonnet-5.5` | OpenRouter |
| GLM-5.3 | `openrouter/z-ai/glm-5.3` with `--model-config harness/glm_openrouter.yaml` | OpenRouter, providers Decart and InferenceNet excluded |
| ORCIDO1 | `openai-api/orchid/orchid01` | Orchid's API |

| Setting | Value |
|---|---|
| Runs per task | 3 (`--epochs 3`) |
| Message limit | 60 |
| Time limit per task | 40 minutes (`--time-limit 2400`) |
| Tool schemas | non-strict (`-M strict_tools=false`; for GLM, set in the YAML) |
| GLM providers | `ignore: [Decart, InferenceNet]`, `require_parameters: true`. In pilot 2 those two providers dropped tool arguments and call ids. |
| Concurrency | `--max-connections 3` per model, four models in parallel |
| Retries | `--retry-on-error 3` |

**What changed from pilot 2:** only the GLM provider exclusion, which was added after pilot 2's provider faults.

## Two batches

The runs went in two batches, so James's tasks could start while Ciara finished her review fixes.

| Batch | Tasks | Commit | Logs | Runs |
|---|---|---|---|---|
| James | 31 (`er-analyst-0011`–`0024`, `wm-advisor-0006`–`0022`) | `e69f58e` (`main`) | `logs/expansion_james/` | 372 |
| Ciara | 29 (`hf-*`, `pe-assoc-0004`–`0012`) | `41d1c86` (`ciara/expansion-tasks`, PR #35 after James's review fixes, approved by James) | `logs/expansion_ciara/` | 348 |

**The run code is the same in both.** Between `e69f58e` and `41d1c86` only Ciara's task files, gold scripts, `harness/specs.py` entries and `harness/build_ciara_expansion_tasks.py` were added. `harness/pilot.py` and the tools are unchanged.

James's batch started before Ciara's blind review of it, an agreed trade-off for time: if her review changed a task, only that task would be rerun. Her review changed no queries, so nothing was rerun (see "Grading fixes" below).

Every log is marked "dirty" because of the untracked `.vscode/` folder, as in pilot 2. Ciara's batch ran from a separate checkout of her branch, where the only untracked file was James's blind answer sheet. Neither affects a run.

## Checks before the runs (4 Dec)

- **Tests:** 273 passed. **Dry run:** passed on 61 tasks on `main`, and on all 90 on Ciara's branch.
- **GLM smoke test:** 3 new tasks, 1 run each (`logs/smoke/`), 3 of 3 passed. No null tool arguments or dropped call ids, the household file was read, and every run ended with a JSON block. It cost about $0.02.

## Run log (4 Dec, New York time)

| Batch | Model | Started | Finished | Runs |
|---|---|---|---|---|
| James | GPT-6.1 Sol | 15:33 | 15:48 | 93/93 |
| James | Claude Sonnet 5.5 | 15:33 | 15:53 | 93/93 |
| James | GLM-5.3 | 15:33 | 17:01 | 93/93 |
| James | ORCIDO1 | 15:33, stopped about 15:43; restarted 16:51 | 17:06 | 93/93 |
| Ciara | GPT-6.1 Sol | 17:20 | 17:35 | 87/87 |
| Ciara | ORCIDO1 | 17:20 | 17:39 | 87/87 |
| Ciara | Claude Sonnet 5.5 | 17:20 | 17:44 | 87/87 |
| Ciara | GLM-5.3 | 17:20 | 19:35 | 87/87 |

All 720 runs completed with no errors.

**Orchid outage:** at the first start, `llm.orchid.ac` answered `/models` but returned 503/504 on every chat request ("App Platform failed to forward this request to the application"). After 72 retries and no completed runs, the ORCIDO1 run was stopped. Andrea was told, and a check every 5 minutes caught the API coming back. The run was then restarted from scratch into the same folder. The stopped attempt left a log with no samples (`…_oBtgWV8ra4hkjRj54nC7AW.eval`). `repeat_report` skips it because it uses the newest complete log per model.

**GLM was the slowest model:** large screens (for example, `hf-quant-0011`, a 60-month beta for every S&P 500 member) took up to 27 minutes and 1.5m tokens per run. One run was retried after an error and then completed.

## Cost

| | |
|---|---|
| Budget events | Andrea raised the key limit to $250 on 3 Dec. The wallet top-up arrived on 4 Dec at 15:25, after a follow-up. Before that it was $18.66, and a later message had to point out that the first top-up hadn't gone through. |
| Key room before the run | $163.66 |
| After James's batch | $125.66, so **$38.00** |
| After Ciara's batch | $74.30, so **$51.36** |
| **Expansion total (OpenRouter)** | **about $89.4**, under the $150–160 estimate |
| ORCIDO1 | on Orchid's own key: 54.4m input and 0.97m output tokens across both batches |

Approximate split from tokens at list prices (Claude and GPT at $2 / $10 per million tokens in / out, GLM at $0.07 / $1.40):

| Model | James's batch | Ciara's batch |
|---|---|---|
| Claude Sonnet 5.5 | about $25 | about $33 |
| GPT-6.1 Sol | about $8 | about $14 |
| GLM-5.3 | about $5 | about $7 |

The batch totals above are measured. The per-model split is estimated: cached input is billed lower, so it slightly overstates.

## Grading fixes after the runs (questions unchanged, so no reruns)

The models see only the query, so these change the grading, not the runs. `repeat_report` regrades every run with the current grader.

| Task | Fix | PR |
|---|---|---|
| `er-analyst-0021` | The question asks only for Meta's Q4 2023 revenue, before it was reported. A reasoned "not reported yet" now passes (`decline_ok`). GPT had failed 3 of 3 for answering correctly. Ciara's blind answer was the same. | #36 |
| `wm-advisor-0019` | The stress test accepts three more readings (`gold_alternatives`): 2022 replayed on today's positions (−$292,008, −18.57%; 4 of 6 GPT and Claude runs read it this way), and either reading with the % over invested assets only, cash excluded (−18.68%, Ciara's blind answer). Every field must come from one reading. | #36, #37 |

Ciara's own review fixes (hf-pm-0018 and the wording changes from James's review) were made **before** her batch ran (`41d1c86`).

## Results

`python -m harness.repeat_report logs/expansion_james`, the same for `logs/expansion_ciara`, then `python -m harness.combine_results`. This writes `review/combined_summary.md`, `review/combined_runs.csv` and `review/figures/combined/`. Automatic grader only. The expansion has 28 runs without a JSON block (Claude 26, ORCIDO1 2). James hand-checked the 13 on his tasks: 12 right (Claude 11, ORCIDO1 1), now in `harness/hand_checks.py` (`EXPANSION_HAND_CORRECT`), and Claude `er-analyst-0017` run 3 wrong. Ciara hand-checked the 15 on her tasks: 12 right (all Claude), also in `EXPANSION_HAND_CORRECT`, and 3 wrong (Claude `hf-quant-0007` runs 1-2, ORCIDO1 `hf-quant-0007` run 3). Claude `hf-quant-0007` run 2 is an API fault, not a model answer: the provider ended the turn on a tool call that never came and returned only the word "placeholder". Pilot 2's 12 were checked earlier. `review/figures/combined/pass_rates.png` now shows both the automatic and the hand-checked bars.

**Hand-checked (final):** Claude 257/270 (95.2%), GPT 246/270 (91.1%, no no-JSON runs), GLM 235/270 (87.0%), ORCIDO1 206/270 (76.3%). Counting Claude's API-fault run as a pass would make it 258/270 (95.6%).

**Failure review (James's 31 tasks):** 53 failed runs, all the model's own mistake; tags confirmed by James on 5 Dec (`review/failure_review_james_expansion_*.csv`).

**Failure review (Ciara's 29 tasks):** 63 failed runs (`review/failure_review_ciara_expansion_*.csv`): 12 hand-checked correct (`format_no_json`), 17 `gave_up_or_looped` (16 out of messages, plus Claude `hf-quant-0007` run 1, which stopped after giving alpha only), 12 `wrong_definition`, 11 `arithmetic`, 5 `wrong_period`, 4 `wrongly_declined`, 1 `hallucinated_number`, 1 `provider_dropped_args` (the only API fault). Patterns: with no compute tool, regressions and long compounding are done by hand and often go wrong (`hf-quant-0007`, `0009`, `0010`, `0011`); GLM and ORCIDO1 use price P&L instead of total return on `hf-pm-0017`; GPT and ORCIDO1 reject the false premise on `hf-quant-0012` but stop at 2023 and never find the 2024 date. GPT's `pe-assoc-0009` run 2 decline says the tools give only current SIC codes; worth checking whether that's a tool gap.

**Gold fix (`pe-assoc-0009`):** the gold summed market cap over primary links only, so Fox's second class (FOX, `linkprim` J) was dropped and Fox's yield was its whole FCF over FOXA's cap (20.19%). Summed over both classes it is 10.56%, so FOXA leaves the top 10 and F (13.94%) is 10th. New helper `share_class_links_on` in `gold/_common.py`, used by `pe-assoc-0008` (gold unchanged) and `pe-assoc-0009`. No run's automatic grade changes.

**Blind review:** Ciara reviewed James's 31 (29 matched; the other two led to the grading fixes above). James reviewed Ciara's 29 (28 matched; hf-pm-0018 fixed in `41d1c86`); his answers are in `review/James_expansion_answers.csv` and his approval is recorded in each task's `reviewed_by`.

| Model | pass@1, 90 tasks (95% CI) | pass^3 |
|---|---|---|
| GPT-6.1 Sol | 91% (86–96%) | 77/90 |
| GLM-5.3 | 87% (82–92%) | 66/90 |
| Claude Sonnet 5.5 | 84% (79–89%) | 60/90 |
| ORCIDO1 | 76% (68–84%) | 61/90 |

The average 95% interval half-width is ±8.8 pts on pilot 2's 30 tasks and ±5.9 on all 90 (both measured).
