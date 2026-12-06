# Combined results: 90 tasks (pilot 2 + December expansion)

Automatic grader only; no judge or human review. pass@1 = share of single runs passing; pass@3 = task passes at least once in 3 runs; pass^3 = task passes in all 3.

## By model

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 | 270 | 84% (79%–89%) | 87/90 | 80/90 | 60/90 |
| openai-api/orchid/orchid01 | 270 | 76% (68%–84%) | 76/90 | 68/90 | 61/90 |
| openai/gpt-6.1-sol | 270 | 91% (86%–96%) | 86/90 | 83/90 | 77/90 |
| z-ai/glm-5.3 | 270 | 87% (82%–92%) | 88/90 | 80/90 | 66/90 |

## By model and set (pilot-2 tasks vs new tasks)

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 · pilot2 | 90 | 84% (75%–94%) | 29/30 | 27/30 | 20/30 |
| anthropic/claude-sonnet-5.5 · expansion | 180 | 84% (77%–91%) | 58/60 | 53/60 | 40/60 |
| openai-api/orchid/orchid01 · pilot2 | 90 | 80% (68%–92%) | 27/30 | 24/30 | 21/30 |
| openai-api/orchid/orchid01 · expansion | 180 | 74% (64%–84%) | 49/60 | 44/60 | 40/60 |
| openai/gpt-6.1-sol · pilot2 | 90 | 96% (90%–100%) | 30/30 | 29/30 | 27/30 |
| openai/gpt-6.1-sol · expansion | 180 | 89% (82%–96%) | 56/60 | 54/60 | 50/60 |
| z-ai/glm-5.3 · pilot2 | 90 | 82% (74%–91%) | 30/30 | 26/30 | 18/30 |
| z-ai/glm-5.3 · expansion | 180 | 89% (83%–95%) | 58/60 | 54/60 | 48/60 |

## By model and firm area

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 · Equity research | 69 | 81% (69%–93%) | 22/23 | 19/23 | 15/23 |
| anthropic/claude-sonnet-5.5 · Hedge funds | 99 | 83% (73%–92%) | 31/33 | 30/33 | 21/33 |
| anthropic/claude-sonnet-5.5 · Private equity | 36 | 81% (66%–96%) | 12/12 | 10/12 | 7/12 |
| anthropic/claude-sonnet-5.5 · Wealth management | 66 | 91% (83%–99%) | 22/22 | 21/22 | 17/22 |
| openai-api/orchid/orchid01 · Equity research | 69 | 94% (85%–100%) | 22/23 | 22/23 | 21/23 |
| openai-api/orchid/orchid01 · Hedge funds | 99 | 68% (53%–83%) | 25/33 | 22/33 | 20/33 |
| openai-api/orchid/orchid01 · Private equity | 36 | 81% (60%–100%) | 11/12 | 9/12 | 9/12 |
| openai-api/orchid/orchid01 · Wealth management | 66 | 67% (50%–83%) | 18/22 | 15/22 | 11/22 |
| openai/gpt-6.1-sol · Equity research | 69 | 96% (87%–100%) | 22/23 | 22/23 | 22/23 |
| openai/gpt-6.1-sol · Hedge funds | 99 | 87% (78%–96%) | 32/33 | 29/33 | 25/33 |
| openai/gpt-6.1-sol · Private equity | 36 | 89% (72%–100%) | 11/12 | 11/12 | 10/12 |
| openai/gpt-6.1-sol · Wealth management | 66 | 94% (85%–100%) | 21/22 | 21/22 | 20/22 |
| z-ai/glm-5.3 · Equity research | 69 | 93% (85%–100%) | 23/23 | 21/23 | 20/23 |
| z-ai/glm-5.3 · Hedge funds | 99 | 85% (77%–93%) | 33/33 | 29/33 | 22/33 |
| z-ai/glm-5.3 · Private equity | 36 | 83% (64%–100%) | 11/12 | 10/12 | 9/12 |
| z-ai/glm-5.3 · Wealth management | 66 | 85% (74%–96%) | 21/22 | 20/22 | 15/22 |

## By model and category

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 · analysis | 39 | 79% (68%–91%) | 13/13 | 12/13 | 6/13 |
| anthropic/claude-sonnet-5.5 · calculation | 87 | 87% (77%–97%) | 28/29 | 25/29 | 23/29 |
| anthropic/claude-sonnet-5.5 · decline | 27 | 89% (73%–100%) | 9/9 | 8/9 | 7/9 |
| anthropic/claude-sonnet-5.5 · lookup | 51 | 92% (85%–99%) | 17/17 | 17/17 | 13/17 |
| anthropic/claude-sonnet-5.5 · screen | 39 | 62% (42%–81%) | 11/13 | 9/13 | 4/13 |
| anthropic/claude-sonnet-5.5 · trap | 27 | 93% (83%–100%) | 9/9 | 9/9 | 7/9 |
| openai-api/orchid/orchid01 · analysis | 39 | 72% (49%–95%) | 10/13 | 10/13 | 8/13 |
| openai-api/orchid/orchid01 · calculation | 87 | 75% (61%–88%) | 26/29 | 21/29 | 18/29 |
| openai-api/orchid/orchid01 · decline | 27 | 100% (100%–100%) | 9/9 | 9/9 | 9/9 |
| openai-api/orchid/orchid01 · lookup | 51 | 98% (94%–100%) | 17/17 | 17/17 | 16/17 |
| openai-api/orchid/orchid01 · screen | 39 | 31% (8%–54%) | 6/13 | 3/13 | 3/13 |
| openai-api/orchid/orchid01 · trap | 27 | 85% (63%–100%) | 8/9 | 8/9 | 7/9 |
| openai/gpt-6.1-sol · analysis | 39 | 100% (100%–100%) | 13/13 | 13/13 | 13/13 |
| openai/gpt-6.1-sol · calculation | 87 | 94% (89%–100%) | 29/29 | 28/29 | 25/29 |
| openai/gpt-6.1-sol · decline | 27 | 100% (100%–100%) | 9/9 | 9/9 | 9/9 |
| openai/gpt-6.1-sol · lookup | 51 | 100% (100%–100%) | 17/17 | 17/17 | 17/17 |
| openai/gpt-6.1-sol · screen | 39 | 56% (33%–80%) | 9/13 | 8/13 | 5/13 |
| openai/gpt-6.1-sol · trap | 27 | 93% (78%–100%) | 9/9 | 8/9 | 8/9 |
| z-ai/glm-5.3 · analysis | 39 | 90% (78%–100%) | 13/13 | 12/13 | 10/13 |
| z-ai/glm-5.3 · calculation | 87 | 83% (73%–92%) | 28/29 | 26/29 | 18/29 |
| z-ai/glm-5.3 · decline | 27 | 100% (100%–100%) | 9/9 | 9/9 | 9/9 |
| z-ai/glm-5.3 · lookup | 51 | 98% (94%–100%) | 17/17 | 17/17 | 16/17 |
| z-ai/glm-5.3 · screen | 39 | 59% (41%–77%) | 12/13 | 7/13 | 4/13 |
| z-ai/glm-5.3 · trap | 27 | 100% (100%–100%) | 9/9 | 9/9 | 9/9 |

## Correctness, format, caps and tokens (per run)

| Model | Correct | Wrong | Judge needed (no JSON) | Format ok | Capped | Input tokens | Output tokens |
|---|---|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 | 227 | 6 | 37 | 230 | 1 | 36,865,602 | 1,617,022 |
| openai-api/orchid/orchid01 | 205 | 63 | 2 | 251 | 14 | 80,223,166 | 1,544,552 |
| openai/gpt-6.1-sol | 246 | 24 | 0 | 264 | 6 | 13,568,942 | 451,244 |
| z-ai/glm-5.3 | 234 | 35 | 1 | 244 | 15 | 60,096,659 | 7,919,344 |

## Tasks whose result changed between runs

- **anthropic/claude-sonnet-5.5:** `er-analyst-0009`, `er-analyst-0011`, `er-analyst-0012`, `er-analyst-0015`, `er-analyst-0017`, `er-analyst-0018`, `er-analyst-0022`, `hf-analyst-0003`, `hf-pm-0001`, `hf-pm-0007`, `hf-pm-0009`, `hf-pm-0010`, `hf-pm-0016`, `hf-pm-0017`, `hf-quant-0005`, `hf-quant-0007`, `hf-quant-0012`, `pe-assoc-0003`, `pe-assoc-0007`, `pe-assoc-0008`, `pe-assoc-0009`, `pe-assoc-0012`, `wm-advisor-0003`, `wm-advisor-0004`, `wm-advisor-0005`, `wm-advisor-0014`, `wm-advisor-0018`
- **openai-api/orchid/orchid01:** `er-analyst-0012`, `hf-quant-0002`, `hf-quant-0003`, `hf-quant-0008`, `hf-quant-0009`, `hf-quant-0010`, `pe-assoc-0003`, `pe-assoc-0009`, `wm-advisor-0002`, `wm-advisor-0004`, `wm-advisor-0005`, `wm-advisor-0010`, `wm-advisor-0013`, `wm-advisor-0017`, `wm-advisor-0020`
- **openai/gpt-6.1-sol:** `hf-quant-0003`, `hf-quant-0004`, `hf-quant-0005`, `hf-quant-0007`, `hf-quant-0008`, `hf-quant-0009`, `hf-quant-0012`, `pe-assoc-0008`, `wm-advisor-0015`
- **z-ai/glm-5.3:** `er-analyst-0002`, `er-analyst-0009`, `er-analyst-0018`, `hf-analyst-0001`, `hf-pm-0002`, `hf-pm-0006`, `hf-pm-0017`, `hf-quant-0002`, `hf-quant-0003`, `hf-quant-0004`, `hf-quant-0005`, `hf-quant-0008`, `hf-quant-0010`, `hf-quant-0011`, `pe-assoc-0003`, `pe-assoc-0008`, `wm-advisor-0002`, `wm-advisor-0005`, `wm-advisor-0010`, `wm-advisor-0012`, `wm-advisor-0014`, `wm-advisor-0019`
