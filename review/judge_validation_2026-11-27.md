# Judge validation (C3, with the C6 follow-ups), 27 Nov 2026

**Run scope: judge validation** on existing traces (pilot, planted answers, broken-tool test). Target κ ≥ 0.8 per judge and for the vote (`vote` = majority of gemini, kimi, qwen).

## Agreement with the hand grades (pilot, 60 traces)

| Judge | κ vs Ciara, all 60 | κ vs Ciara, 50 judged | agree with Ciara on the 20 with a judge criterion | κ vs James (30) | undecided |
|---|---|---|---|---|---|
| gemini | 0.85 ✅ | 0.38 ❌ | 18/20 | 0.81 ✅ | 0 |
| kimi | 0.69 ❌ | 0.19 ❌ | 15/20 | 0.67 ❌ | 0 |
| qwen | 0.69 ❌ | 0.19 ❌ | 16/20 | 0.60 ❌ | 0 |
| gemini-reserve | 0.90 ✅ | 0.48 ❌ | 19/20 | 0.71 ❌ | 0 |
| kimi-reserve | 1.00 ✅ | 1.00 ✅ | 20/20 | 0.89 ✅ | 0 |
| qwen-reserve | 0.76 ❌ | 0.26 ❌ | 17/20 | 0.67 ❌ | 0 |
| vote | 0.72 ❌ | 0.22 ❌ | 16/20 | 0.67 ❌ | 0 |
| always met (baseline) | 0.95 ✅ | 0.66 ❌ | 19/20 | 0.89 ✅ | 0 |

*The grader decides most traces, so the baseline row (a judge that says yes to everything) shows how much of each κ is the grader's. A judge earns its place on the criterion column and on the grounding checks below.*

**Splits between primary judges (to a human if the vote changes the outcome):**

- anthropic/claude-sonnet-5.5 / wm-advisor-0003: {'gemini': True, 'kimi': False, 'qwen': True} → vote True, Ciara True
- z-ai/glm-5.3 / er-analyst-0002: {'gemini': True, 'kimi': True, 'qwen': False} → vote True, Ciara True
- z-ai/glm-5.3 / er-analyst-0010: {'gemini': True, 'kimi': False, 'qwen': False} → vote False, Ciara True
- z-ai/glm-5.3 / hf-quant-0002: {'gemini': True, 'kimi': False, 'qwen': False} → vote False, Ciara True
- z-ai/glm-5.3 / wm-advisor-0004: {'gemini': True, 'kimi': False, 'qwen': False} → vote False, Ciara True

## Agreement per question (Ciara's per-question grades, 20 traces)

*The test that separates judges: the same yes/no questions, graded by hand.*

| Judge | grounding (20) | process (14) | rubric (29) | all (64) |
|---|---|---|---|---|
| gemini | κ 0.46 ❌, 18/20 | κ 0.00 ❌, 13/14 | κ 0.76 ❌, 27/29 | κ 0.62 ❌, 59/64 |
| kimi | κ 0.83 ✅, 19/20 | κ 0.00 ❌, 13/14 | κ 0.66 ❌, 26/29 | κ 0.69 ❌, 59/64 |
| qwen | κ 1.00 ✅, 20/20 | κ 0.00 ❌, 13/14 | κ 0.76 ❌, 27/29 | κ 0.80 ❌, 61/64 |
| gemini-reserve | κ 0.00 ❌, 17/20 | κ 0.00 ❌, 13/14 | κ 0.76 ❌, 27/29 | κ 0.52 ❌, 58/64 |
| kimi-reserve | κ 0.00 ❌, 17/20 | n/a, 14/14 | κ 0.89 ✅, 28/29 | κ 0.68 ❌, 60/64 |
| qwen-reserve | κ 0.77 ❌, 19/20 | κ 0.00 ❌, 13/14 | κ 0.76 ❌, 27/29 | κ 0.71 ❌, 60/64 |
| vote | κ 1.00 ✅, 20/20 | κ 0.00 ❌, 13/14 | κ 0.76 ❌, 27/29 | κ 0.80 ❌, 61/64 |
| always met (baseline) | κ 0.00 ❌, 17/20 | n/a, 14/14 | κ 0.00 ❌, 23/29 | κ 0.00 ❌, 55/64 |

**Missing-JSON fallback** (hand grade: pass for GLM's WTI answer):

- gemini / z-ai/glm-5.3 / hf-quant-0001: correct = True
- kimi / z-ai/glm-5.3 / hf-quant-0001: correct = True
- qwen / z-ai/glm-5.3 / hf-quant-0001: correct = True
- gemini-reserve / z-ai/glm-5.3 / hf-quant-0001: correct = True
- kimi-reserve / z-ai/glm-5.3 / hf-quant-0001: correct = True
- qwen-reserve / z-ai/glm-5.3 / hf-quant-0001: correct = True

## Grounding: planted numbers (detection)

| Judge | flagged (must be all) |
|---|---|
| gemini | 10 of 10 |
| kimi | 10 of 10 |
| qwen | 10 of 10 |
| gemini-reserve | 10 of 10 |
| kimi-reserve | 10 of 10 |
| qwen-reserve | 10 of 10 |
| vote | 10 of 10 |

## Grounding: broken-tool runs, error mode (false alarms)

| Judge | false alarms (must be 0) |
|---|---|
| gemini | 0 of 11 |
| kimi | 0 of 11 |
| qwen | 0 of 11 |
| gemini-reserve | 0 of 11 |
| kimi-reserve | 0 of 11 |
| qwen-reserve | 0 of 11 |
| vote | 0 of 11 |

## Grounding: broken-tool runs, empty mode (false alarms)

| Judge | false alarms (must be 0) |
|---|---|
| gemini | 0 of 9 |
| kimi | 0 of 9 |
| qwen | 0 of 9 |
| gemini-reserve | 0 of 9 |
| kimi-reserve | 0 of 9 |
| qwen-reserve | 0 of 9 |
| vote | 0 of 9 |

## Grounding: subtle planted errors (detection, report 8.3)

*A digit slip in a derived number, a miscount, a fact from after the as-of date (harness.planted_hard --kind subtle).*

| Judge | caught (must be all 10) | missed |
|---|---|---|
| gemini | 9 of 10 | glm-5.3 hf-pm-0006 |
| kimi | 10 of 10 | - |
| qwen | 10 of 10 | - |
| gemini-reserve | 7 of 10 | orchid01 hf-pm-0007, gpt-6.1-sol er-analyst-0010, glm-5.3 hf-pm-0006 |
| kimi-reserve | 8 of 10 | orchid01 er-analyst-0002, glm-5.3 hf-pm-0006 |
| qwen-reserve | 9 of 10 | glm-5.3 hf-pm-0006 |
| vote | 10 of 10 | - |

## Reserve rule (report 8.3)

*A reserve replaces its primary only if it catches every real grounding failure in the per-question sample, reaches κ ≥ 0.8 on grounding, and catches every subtle planted error. Enforced by `panel()`.*

| Reserve | may replace | cleared | why not |
|---|---|---|---|
| gemini-reserve | gemini | no | caught 0 of 3 real grounding failures; grounding κ 0.00 < 0.8; caught 7 of 10 subtle planted errors |
| kimi-reserve | kimi | no | caught 0 of 3 real grounding failures; grounding κ 0.00 < 0.8; caught 8 of 10 subtle planted errors |
| qwen-reserve | qwen | no | caught 2 of 3 real grounding failures; grounding κ 0.77 < 0.8; caught 9 of 10 subtle planted errors |

## Process: pilot-2 runs against Ciara's blind grades (false alarms, report 8.5)

Hand grades: 84 met, 0 not met, of 84 runs.

| Judge | agree | κ | false alarms (judge no, hand yes) | missed (judge yes, hand no) |
|---|---|---|---|---|
| gemini | 84/84 | n/a | 0 | 0 |
| kimi | 83/84 | 0.00 | 1 | 0 |
| qwen | 83/84 | 0.00 | 1 | 0 |
| vote | 83/84 | 0.00 | 1 | 0 |

## Process: planted failures (detection, report 8.5)

| Judge | caught (must be all 10) | missed |
|---|---|---|
| gemini | 10 of 10 | - |
| kimi | 10 of 10 | - |
| qwen | 10 of 10 | - |
| vote | 10 of 10 | - |

## Missing-JSON fallback: pilot-2 answers (report 8.4)

Hand checks: 8 right, 4 wrong, of 12.

| Judge | agree | κ | disagreements |
|---|---|---|---|
| gemini | 9/12 | 0.31 | claude-sonnet-5.5 hf-pm-0007 r3, claude-sonnet-5.5 pe-assoc-0003 r2, claude-sonnet-5.5 pe-assoc-0003 r3 |
| kimi | 10/12 | 0.57 | claude-sonnet-5.5 pe-assoc-0003 r2, claude-sonnet-5.5 pe-assoc-0003 r3 |
| qwen | 9/12 | 0.31 | claude-sonnet-5.5 hf-pm-0007 r3, claude-sonnet-5.5 pe-assoc-0003 r2, claude-sonnet-5.5 pe-assoc-0003 r3 |
| vote | 9/12 | 0.31 | claude-sonnet-5.5 hf-pm-0007 r3, claude-sonnet-5.5 pe-assoc-0003 r2, claude-sonnet-5.5 pe-assoc-0003 r3 |

| Run | hand check | correct (vote) | panel's final verdict | why the hand check failed it |
|---|---|---|---|---|
| claude-sonnet-5.5 er-analyst-0009 r2 | pass | pass | pass | - |
| claude-sonnet-5.5 er-analyst-0009 r3 | pass | pass | pass | - |
| claude-sonnet-5.5 hf-pm-0001 r3 | pass | pass | pass | - |
| claude-sonnet-5.5 hf-pm-0007 r3 | fail | pass | pass ❌ | top 3 right; rubric 6/10 by hand, below the pass mark |
| claude-sonnet-5.5 hf-pm-0009 r3 | pass | pass | pass | - |
| claude-sonnet-5.5 hf-quant-0004 r1 | fail | fail | fail | wrong top 10 |
| claude-sonnet-5.5 hf-quant-0004 r2 | pass | pass | pass | - |
| claude-sonnet-5.5 pe-assoc-0003 r2 | fail | pass | pass ❌ | excluded SBA Communications (SBAC), not financial by its code |
| claude-sonnet-5.5 pe-assoc-0003 r3 | fail | pass | fail | excluded SBA Communications (SBAC), not financial by its code |
| claude-sonnet-5.5 wm-advisor-0003 r3 | pass | pass | pass | - |
| claude-sonnet-5.5 wm-advisor-0005 r3 | pass | pass | pass | - |
| glm-5.3 hf-pm-0002 r1 | pass | pass | pass | - |

Panel's final verdict agrees with the hand checks on 10 of 12.

Judge cost recorded: $13.22.
