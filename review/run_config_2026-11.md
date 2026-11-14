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
| Code | `main` at `47ff783` (list inputs, correctness/format split) |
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
- the OpenRouter **account** behind the key was nearly empty (about $5–17; auto-reload adds about $15 at a time). At that balance OpenRouter refuses requests while several are in flight (`402 in_flight_budget_exhausted`), which stopped the GLM and Claude runs partway. Andrea asked to add about $150 in one go.

**Order of runs:** GLM-5.3 and ORCIDO1 first. Claude and GPT once the account has credit. Interrupted runs are resumed with `inspect eval-retry <log>`, which redoes only the unfinished runs; concurrency was lowered (`--max-connections` 2–4) because of the in-flight check. Concurrency changes speed, not results.

## Run log (J6)

| Model | Started | Finished | OpenRouter spend | Notes |
|---|---|---|---|---|
| GLM-5.3 | 14 Nov 11:13 | in progress (retries after 402 stops) | about $2.5 so far | 2 stops on `402 in_flight_budget_exhausted`; resumed |
| ORCIDO1 | 14 Nov 11:13 | **14 Nov 11:24, 90/90** | Orchid's key (25.9m input, 0.57m output tokens) | none |
| Claude Sonnet 5.5 | 14 Nov 11:37 | **paused at 33/90** | about $6.4 so far | stopped by the 402; resumes once the account has credit |
| GPT-6.1 Sol | waiting for credit | | | |

Key spend: $27.87 before pilot 2, $38.23 at 11:55 on 14 Nov.
