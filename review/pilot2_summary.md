# Repeated runs: pilot2

Automatic grader only; no judge or human review. pass@1 = share of single runs passing; pass@3 = task passes at least once in 3 runs; pass^3 = task passes in all 3.

## By model

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 | 90 | 84% (75%–94%) | 29/30 | 27/30 | 20/30 |
| openai-api/orchid/orchid01 | 90 | 80% (68%–92%) | 27/30 | 24/30 | 21/30 |
| openai/gpt-6.1-sol | 90 | 96% (90%–100%) | 30/30 | 29/30 | 27/30 |
| z-ai/glm-5.3 | 90 | 82% (74%–91%) | 30/30 | 26/30 | 18/30 |

## By model and category

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 · analysis | 12 | 75% (59%–91%) | 4/4 | 4/4 | 1/4 |
| anthropic/claude-sonnet-5.5 · calculation | 33 | 91% (78%–100%) | 11/11 | 10/11 | 9/11 |
| anthropic/claude-sonnet-5.5 · decline | 9 | 89% (67%–100%) | 3/3 | 3/3 | 2/3 |
| anthropic/claude-sonnet-5.5 · lookup | 18 | 94% (84%–100%) | 6/6 | 6/6 | 5/6 |
| anthropic/claude-sonnet-5.5 · screen | 9 | 33% (0%–71%) | 2/3 | 1/3 | 0/3 |
| anthropic/claude-sonnet-5.5 · trap | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| openai-api/orchid/orchid01 · analysis | 12 | 67% (20%–100%) | 3/4 | 3/4 | 2/4 |
| openai-api/orchid/orchid01 · calculation | 33 | 82% (66%–98%) | 11/11 | 9/11 | 7/11 |
| openai-api/orchid/orchid01 · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| openai-api/orchid/orchid01 · lookup | 18 | 100% (100%–100%) | 6/6 | 6/6 | 6/6 |
| openai-api/orchid/orchid01 · screen | 9 | 11% (0%–33%) | 1/3 | 0/3 | 0/3 |
| openai-api/orchid/orchid01 · trap | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| openai/gpt-6.1-sol · analysis | 12 | 100% (100%–100%) | 4/4 | 4/4 | 4/4 |
| openai/gpt-6.1-sol · calculation | 33 | 97% (91%–100%) | 11/11 | 11/11 | 10/11 |
| openai/gpt-6.1-sol · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| openai/gpt-6.1-sol · lookup | 18 | 100% (100%–100%) | 6/6 | 6/6 | 6/6 |
| openai/gpt-6.1-sol · screen | 9 | 67% (29%–100%) | 3/3 | 2/3 | 1/3 |
| openai/gpt-6.1-sol · trap | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| z-ai/glm-5.3 · analysis | 12 | 92% (75%–100%) | 4/4 | 4/4 | 3/4 |
| z-ai/glm-5.3 · calculation | 33 | 73% (58%–88%) | 11/11 | 9/11 | 4/11 |
| z-ai/glm-5.3 · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| z-ai/glm-5.3 · lookup | 18 | 94% (84%–100%) | 6/6 | 6/6 | 5/6 |
| z-ai/glm-5.3 · screen | 9 | 44% (23%–66%) | 3/3 | 1/3 | 0/3 |
| z-ai/glm-5.3 · trap | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |

## Correctness, format, caps and tokens (per run)

| Model | Correct | Wrong | Judge needed (no JSON) | Format ok | Capped | Input tokens | Output tokens |
|---|---|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 | 76 | 3 | 11 | 76 | 1 | 13,392,465 | 553,119 |
| openai-api/orchid/orchid01 | 72 | 18 | 0 | 83 | 6 | 25,859,150 | 570,307 |
| openai/gpt-6.1-sol | 86 | 4 | 0 | 90 | 0 | 4,067,165 | 180,698 |
| z-ai/glm-5.3 | 74 | 15 | 1 | 83 | 4 | 20,786,846 | 1,497,403 |

## Tasks whose result changed between runs

- **anthropic/claude-sonnet-5.5:** `er-analyst-0009`, `hf-pm-0001`, `hf-pm-0007`, `hf-pm-0009`, `hf-quant-0005`, `pe-assoc-0003`, `wm-advisor-0003`, `wm-advisor-0004`, `wm-advisor-0005`
- **openai-api/orchid/orchid01:** `hf-quant-0002`, `hf-quant-0003`, `pe-assoc-0003`, `wm-advisor-0002`, `wm-advisor-0004`, `wm-advisor-0005`
- **openai/gpt-6.1-sol:** `hf-quant-0003`, `hf-quant-0004`, `hf-quant-0005`
- **z-ai/glm-5.3:** `er-analyst-0002`, `er-analyst-0009`, `hf-analyst-0001`, `hf-pm-0002`, `hf-pm-0006`, `hf-quant-0002`, `hf-quant-0003`, `hf-quant-0004`, `hf-quant-0005`, `pe-assoc-0003`, `wm-advisor-0002`, `wm-advisor-0005`
