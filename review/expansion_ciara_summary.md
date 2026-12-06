# Repeated runs: expansion_ciara

Automatic grader only; no judge or human review. pass@1 = share of single runs passing; pass@3 = task passes at least once in 3 runs; pass^3 = task passes in all 3.

## By model

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 | 87 | 83% (73%–92%) | 28/29 | 26/29 | 18/29 |
| openai-api/orchid/orchid01 | 87 | 71% (56%–87%) | 23/29 | 20/29 | 19/29 |
| openai/gpt-6.1-sol | 87 | 85% (74%–96%) | 27/29 | 25/29 | 22/29 |
| z-ai/glm-5.3 | 87 | 89% (79%–98%) | 28/29 | 26/29 | 23/29 |

## By model and category

| Group | Runs | pass@1 (95% CI) | pass@3 | ≥ 2 of 3 | pass^3 (3 of 3) |
|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 · analysis | 12 | 75% (59%–91%) | 4/4 | 4/4 | 1/4 |
| anthropic/claude-sonnet-5.5 · calculation | 27 | 89% (73%–100%) | 9/9 | 8/9 | 7/9 |
| anthropic/claude-sonnet-5.5 · decline | 9 | 78% (34%–100%) | 3/3 | 2/3 | 2/3 |
| anthropic/claude-sonnet-5.5 · lookup | 15 | 93% (80%–100%) | 5/5 | 5/5 | 4/5 |
| anthropic/claude-sonnet-5.5 · screen | 15 | 67% (31%–100%) | 4/5 | 4/5 | 2/5 |
| anthropic/claude-sonnet-5.5 · trap | 9 | 89% (67%–100%) | 3/3 | 3/3 | 2/3 |
| openai-api/orchid/orchid01 · analysis | 12 | 75% (26%–100%) | 3/4 | 3/4 | 3/4 |
| openai-api/orchid/orchid01 · calculation | 27 | 67% (38%–95%) | 7/9 | 6/9 | 5/9 |
| openai-api/orchid/orchid01 · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| openai-api/orchid/orchid01 · lookup | 15 | 100% (100%–100%) | 5/5 | 5/5 | 5/5 |
| openai-api/orchid/orchid01 · screen | 15 | 33% (0%–69%) | 3/5 | 1/5 | 1/5 |
| openai-api/orchid/orchid01 · trap | 9 | 67% (1%–100%) | 2/3 | 2/3 | 2/3 |
| openai/gpt-6.1-sol · analysis | 12 | 100% (100%–100%) | 4/4 | 4/4 | 4/4 |
| openai/gpt-6.1-sol · calculation | 27 | 85% (69%–100%) | 9/9 | 8/9 | 6/9 |
| openai/gpt-6.1-sol · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| openai/gpt-6.1-sol · lookup | 15 | 100% (100%–100%) | 5/5 | 5/5 | 5/5 |
| openai/gpt-6.1-sol · screen | 15 | 53% (9%–98%) | 3/5 | 3/5 | 2/5 |
| openai/gpt-6.1-sol · trap | 9 | 78% (34%–100%) | 3/3 | 2/3 | 2/3 |
| z-ai/glm-5.3 · analysis | 12 | 83% (51%–100%) | 4/4 | 3/4 | 3/4 |
| z-ai/glm-5.3 · calculation | 27 | 96% (89%–100%) | 9/9 | 9/9 | 8/9 |
| z-ai/glm-5.3 · decline | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |
| z-ai/glm-5.3 · lookup | 15 | 100% (100%–100%) | 5/5 | 5/5 | 5/5 |
| z-ai/glm-5.3 · screen | 15 | 53% (20%–87%) | 4/5 | 3/5 | 1/5 |
| z-ai/glm-5.3 · trap | 9 | 100% (100%–100%) | 3/3 | 3/3 | 3/3 |

## Correctness, format, caps and tokens (per run)

| Model | Correct | Wrong | Judge needed (no JSON) | Format ok | Capped | Input tokens | Output tokens |
|---|---|---|---|---|---|---|---|
| anthropic/claude-sonnet-5.5 | 72 | 1 | 14 | 73 | 0 | 13,489,502 | 611,273 |
| openai-api/orchid/orchid01 | 62 | 24 | 1 | 80 | 5 | 31,799,921 | 588,518 |
| openai/gpt-6.1-sol | 74 | 13 | 0 | 84 | 3 | 6,087,390 | 144,419 |
| z-ai/glm-5.3 | 77 | 10 | 0 | 75 | 8 | 21,389,612 | 3,527,535 |

## Tasks whose result changed between runs

- **anthropic/claude-sonnet-5.5:** `hf-analyst-0003`, `hf-pm-0010`, `hf-pm-0016`, `hf-pm-0017`, `hf-quant-0007`, `hf-quant-0012`, `pe-assoc-0007`, `pe-assoc-0008`, `pe-assoc-0009`, `pe-assoc-0012`
- **openai-api/orchid/orchid01:** `hf-quant-0008`, `hf-quant-0009`, `hf-quant-0010`, `pe-assoc-0009`
- **openai/gpt-6.1-sol:** `hf-quant-0007`, `hf-quant-0008`, `hf-quant-0009`, `hf-quant-0012`, `pe-assoc-0008`
- **z-ai/glm-5.3:** `hf-pm-0017`, `hf-quant-0008`, `hf-quant-0010`, `hf-quant-0011`, `pe-assoc-0008`
