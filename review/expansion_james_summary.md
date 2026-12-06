# Repeated runs: expansion_james

Automatic grader only; no judge or human review. pass@1 = share of single runs passing; pass@3 = task passes at least once in 3 runs; pass^3 = task passes in all 3.

## By model

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 | 93 | 85% (75%–94%) | 30/31 | 27/31 | 22/31 |
| openai-api/orchid/orchid01 | 93 | 76% (63%–90%) | 26/31 | 24/31 | 21/31 |
| openai/gpt-6.1-sol | 93 | 92% (84%–100%) | 29/31 | 29/31 | 28/31 |
| z-ai/glm-5.3 | 93 | 89% (80%–98%) | 30/31 | 28/31 | 25/31 |

## By model and category

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 · analysis | 15 | 87% (61%–100%) | 5/5 | 4/5 | 4/5 |
| anthropic/claude-sonnet-5.5 · calculation | 27 | 81% (57%–100%) | 8/9 | 7/9 | 7/9 |
| anthropic/claude-sonnet-5.5 · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| anthropic/claude-sonnet-5.5 · lookup | 18 | 89% (75%–100%) | 6/6 | 6/6 | 4/6 |
| anthropic/claude-sonnet-5.5 · screen | 15 | 73% (49%–98%) | 5/5 | 4/5 | 2/5 |
| anthropic/claude-sonnet-5.5 · trap | 9 | 89% (67%–100%) | 3/3 | 3/3 | 2/3 |
| openai-api/orchid/orchid01 · analysis | 15 | 73% (35%–100%) | 4/5 | 4/5 | 3/5 |
| openai-api/orchid/orchid01 · calculation | 27 | 74% (48%–100%) | 8/9 | 6/9 | 6/9 |
| openai-api/orchid/orchid01 · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| openai-api/orchid/orchid01 · lookup | 18 | 94% (84%–100%) | 6/6 | 6/6 | 5/6 |
| openai-api/orchid/orchid01 · screen | 15 | 40% (0%–88%) | 2/5 | 2/5 | 2/5 |
| openai-api/orchid/orchid01 · trap | 9 | 89% (67%–100%) | 3/3 | 3/3 | 2/3 |
| openai/gpt-6.1-sol · analysis | 15 | 100% (100%–100%) | 5/5 | 5/5 | 5/5 |
| openai/gpt-6.1-sol · calculation | 27 | 100% (100%–100%) | 9/9 | 9/9 | 9/9 |
| openai/gpt-6.1-sol · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| openai/gpt-6.1-sol · lookup | 18 | 100% (100%–100%) | 6/6 | 6/6 | 6/6 |
| openai/gpt-6.1-sol · screen | 15 | 53% (9%–98%) | 3/5 | 3/5 | 2/5 |
| openai/gpt-6.1-sol · trap | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| z-ai/glm-5.3 · analysis | 15 | 93% (80%–100%) | 5/5 | 5/5 | 4/5 |
| z-ai/glm-5.3 · calculation | 27 | 81% (59%–100%) | 8/9 | 8/9 | 6/9 |
| z-ai/glm-5.3 · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| z-ai/glm-5.3 · lookup | 18 | 100% (100%–100%) | 6/6 | 6/6 | 6/6 |
| z-ai/glm-5.3 · screen | 15 | 73% (41%–100%) | 5/5 | 3/5 | 3/5 |
| z-ai/glm-5.3 · trap | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |

## Correctness, format, caps and tokens (per run)

| Model | Correct | Wrong | Judge needed (no JSON) | Format ok | Capped | Input tokens | Output tokens |
|---|---|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 | 79 | 2 | 12 | 81 | 0 | 9,983,635 | 452,630 |
| openai-api/orchid/orchid01 | 71 | 21 | 1 | 88 | 3 | 22,564,095 | 385,727 |
| openai/gpt-6.1-sol | 86 | 7 | 0 | 90 | 3 | 3,414,387 | 126,127 |
| z-ai/glm-5.3 | 83 | 10 | 0 | 86 | 3 | 17,920,201 | 2,894,406 |

## Tasks whose result changed between runs

- **anthropic/claude-sonnet-5.5:** `er-analyst-0011`, `er-analyst-0012`, `er-analyst-0015`, `er-analyst-0017`, `er-analyst-0018`, `er-analyst-0022`, `wm-advisor-0014`, `wm-advisor-0018`
- **openai-api/orchid/orchid01:** `er-analyst-0012`, `wm-advisor-0010`, `wm-advisor-0013`, `wm-advisor-0017`, `wm-advisor-0020`
- **openai/gpt-6.1-sol:** `wm-advisor-0015`
- **z-ai/glm-5.3:** `er-analyst-0018`, `wm-advisor-0010`, `wm-advisor-0012`, `wm-advisor-0014`, `wm-advisor-0019`
