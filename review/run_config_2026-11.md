# Pilot 2: run configuration (J1) and cost (J2)

**Scope (Andrea, 10 Nov):** the 30 pilot tasks × 4 models × 3 runs = **360 runs**, every model on the same tasks, tools and settings. Andrea approved the models below, the judge-validation spend and reporting several pass@k values on WhatsApp on 12 Nov. Ciara agreed the OpenAI model and the 40-minute limit on 12 Nov.

## Models

| Model | Inspect model name | Access | Runs |
|---|---|---|---|
| Claude Sonnet 5.5 | `openrouter/anthropic/claude-sonnet-5.5` | OpenRouter (Orchid's key) | 90 |
| GPT-6.1 Sol | `openrouter/openai/gpt-6.1-sol` | OpenRouter | 90 |
| GLM-5.3 | `openrouter/z-ai/glm-5.3` | OpenRouter | 90 |
| ORCIDO1 | `openai-api/orchid/orchid01` | Orchid's API (`https://llm.orchid.ac/v1`), after Andrea's update | 90 |

OpenRouter can route a model to different providers (GPT-6.1 Sol was served by OpenAI, Azure or Amazon Bedrock); the provider isn't pinned.

## Settings (identical for every model)

| Setting | Value |
|---|---|
| Code | ORCIDO1 and GLM-5.3 at `47ff783` (`main`); Claude and GPT at `fb19c3c` (this branch). The run code is identical in both; see "Which commit each model ran at" |
| Tasks | all 30 in `tasks/` |
| Runs per task | 3 (`--epochs 3`) |
| Message limit | 60 |
| Tool-output display limit | 64 KB |
| Time limit per task | 40 minutes (`--time-limit 2400`), so a runaway reply can't stall a run |
| Temperature | each provider's default |
| Tool schemas | non-strict (`-M strict_tools=false`) |
| Logs | `logs/pilot2/` |

**Why non-strict tool schemas:** Inspect sends tool definitions in OpenAI's "strict" mode by default. OpenAI rejects that for any tool with an optional argument (e.g. `limit` on `search_company`), so GPT-6.1 Sol failed every call. Turning it off for all four models keeps the tools identical. `harness/try_query.py` does the same.

**Command (one per model):**
```
inspect eval harness/pilot.py --model <model> --epochs 3 --time-limit 2400 -M strict_tools=false --log-dir logs/pilot2
```
Summary: `python -m harness.repeat_report logs/pilot2` writes `review/pilot2_summary.md` and `review/pilot2_runs.csv`.

## Which commit each model ran at (corrected 16 Nov, after Ciara's review)

| Model | Commit in the log | Marked "dirty" |
|---|---|---|
| ORCIDO1 | `47ff783` | yes |
| GLM-5.3 (final log, resumed with `eval-retry`) | `47ff783` | yes |
| Claude Sonnet 5.5 (final log, resumed with `eval-retry`; its first 33 runs started before `fb19c3c` was committed) | `fb19c3c` | yes |
| GPT-6.1 Sol | `fb19c3c` | yes |

**Same run code in both:** `47ff783` → `fb19c3c` changes only `harness/repeat_report.py` (new summary script) and `harness/try_query.py` (non-strict schemas for the one-question runner). Neither is used by `inspect eval harness/pilot.py`. The tools, tasks, prompt, graders and limits are identical, and the non-strict setting was passed on the command line for all four models.

**Why every log says "dirty":** Inspect marks a run dirty if `git status --porcelain` shows anything, including untracked files. The `.vscode/` editor-settings folder is always untracked on James's machine.
- **At the ORCIDO1 and GLM starts (11:13):** also the uncommitted `try_query.py` change and the untracked new files `repeat_report.py`, `harness_checks_2026-11-14.md` and this note.
- **At the Claude and GPT starts (11:51):** only `.vscode/`, as far as we can tell.

None of these files affects a run.

## Checks before the runs (14 Nov, `review/harness_checks_2026-11-14.md`)
- **GPT-6.1 Sol:** passes both harness checks once strict schemas are off.
- **ORCIDO1 after Andrea's update:** the two-call check passes. In the one-tool check the data reached the agent correctly, but it computed 1 / 0.93422997 as 1.0693 instead of 1.0704. That's a model arithmetic error, not a harness fault, so the runs went ahead.

## Cost (J2)

| | |
|---|---|
| OpenRouter key before pilot 2 | $27.87 spent of a **$50 limit** (about $22 left) |
| Prices (OpenRouter, per m tokens in / out) | Claude Sonnet 5.5 $2 / $10; GPT-6.1 Sol $2 / $10; GLM-5.3 $0.07 / $1.40 |
| Estimate for the 270 OpenRouter runs | $30–65 given on 12 Nov. **Revised 14 Nov to about $60–125:** ORCIDO1 averaged ~290k input tokens per run, so Claude and GPT at $2 / $10 come to roughly $30–60 each for 90 runs; GLM about $2–3 |
| Judge validation (Ciara) | about $4–7, approved 12 Nov |

**Budget events on 14 Nov:**
- the key limit was still $50; Andrea raised it to **$100** at 11:18 (asked to go to about $150 for GPT);
- the OpenRouter **account** behind the key was nearly empty (about $5–17; auto-reload adds about $15 at a time). At that balance OpenRouter refuses requests while several are in flight (`402 in_flight_budget_exhausted`), which stopped the GLM and Claude runs partway. We asked Andrea to add about $150 in one go, and he did.

**Order of runs:** GLM-5.3 and ORCIDO1 first. Claude and GPT once the account has credit. Interrupted runs are resumed with `inspect eval-retry <log>`, which redoes only the unfinished runs; concurrency was lowered (`--max-connections` 2–4) because of the in-flight check. Concurrency changes speed, not results.

## Run log (J6)

| Model | Started | Finished | Cost | Notes |
|---|---|---|---|---|
| ORCIDO1 | 14 Nov 11:13 | 11:24, **90/90** | Orchid's key (25.9m input, 0.57m output tokens) | none |
| GLM-5.3 | 14 Nov 11:13 | about 12:20, **90/90** | about $3.6* | stopped twice by `402 in_flight_budget_exhausted`; resumed with `eval-retry` |
| Claude Sonnet 5.5 | 14 Nov 11:37 | about 12:05, **90/90** | about $32* | stopped at 33/90 by the same 402; resumed after Andrea added credit |
| GPT-6.1 Sol | 14 Nov 11:51 | about 12:04, **90/90** | about $10* | none |
| **Total on the OpenRouter key** | | | **$45.16** ($27.87 → $73.03) | includes the stopped attempts and the 14 Nov harness checks |

\* Per-model split estimated from tokens × list price; the total is the key's actual spend.

**Budget changes on 14 Nov (Andrea):** key limit $50 → $100 → **$150**; **$150 of credit added** to the account; auto-reload raised.

**Final logs** (one per model, each with all 90 runs; superseded partial logs are kept locally only):
- ORCIDO1 `2026-11-14T16-13-29…cKXaw6Wx7fAMV8K7p34SDE.eval`
- GLM-5.3 `2026-11-14T16-24-58…HfPqCGzmASM86GZ5QQKNkT.eval`
- Claude `2026-11-14T16-51-14…mFYkyGtzNKkLk5Eu6si8j5.eval`
- GPT `2026-11-14T16-51-14…HBJ65JUkKf3QgyqQrGZLs2.eval`

Results: `review/pilot2_summary.md` (per model and category) and `review/pilot2_runs.csv` (one row per run).

## For the next run (added 30 Nov)

- **GLM-5.3:** run with `--model-config harness/glm_openrouter.yaml` in place of `-M strict_tools=false`. It keeps OpenRouter away from the two providers that dropped GLM's tool arguments in pilot 2 (Decart, InferenceNet); the file has the details. Check a few GLM runs' tool arguments before the full run, since other providers weren't tested.
- **Hand-grading sheets** (`python -m harness.report`) now show each answer in full. The 1,500-character cut hid part of the `wm-advisor-0004` answer (B5).
