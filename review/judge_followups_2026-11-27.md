# Judge follow-ups before the full run (C6), 27 Nov 2026

**Scope:** the "before the full run" items in section 8.6 of the pilot-2 report, plus the
wm-advisor-0004 wording (5.2). No judge has been called yet: everything below is prepared and
dry-run. Results go into `python -m harness.judge_agreement --write`, which now has a section for
each item.

## What changed

| Report item | Change | Where |
|---|---|---|
| Bug found on the way | Judge results were keyed by model and task only. Pilot 2 has 3 runs per task, so a resumed run would have judged only run 1. Every row now records its run (`epoch`); first-pilot rows count as run 1. | `harness/judges.py` |
| 8.2 rubric | Criteria with several parts are asked one part at a time (`rubric_3a`, `rubric_3b`, ...). A criterion earns its points only if every part is met, so scores and the 7-point pass mark mean what they did. Split: hf-pm-0006 #1, #2; wm-advisor-0003 #3, #4, #5; wm-advisor-0004 #2, #3, #5; hf-pm-0007 #2. | `tasks/*.json` (`parts`), `harness/judges.py` |
| 8.2 fiscal year | hf-analyst-0001's criterion now says "FY2024" alone is enough (the hand grade's reading). **James's task: needs his OK.** | `harness/specs.py` |
| 5.2 tax-loss wording | wm-advisor-0004 now asks for the total "if every loss lot were sold that day (count a lot even if its loss is at risk under the wash-sale rule, and flag it)". The gold answer ($219,583.50) is unchanged. | `tasks/wm-advisor-0004.json` |
| 8.3 subtle planted errors | 10 correct pilot-2 answers, each with one small grounding error: 4 digit slips in a derived number (0.1-5% off), 3 counts off by one, 3 true facts from after the as-of date. The JSON values are kept, so the grader still passes them. | `harness/planted_hard.py --kind subtle` → `review/judges/planted_subtle_cases.json` |
| 8.3 reserve rule | A reserve replaces its primary only if it catches all 3 real grounding failures in the per-question sample, reaches κ ≥ 0.8 on grounding, and catches every subtle planted error. `panel()` refuses a swap otherwise. Today no reserve is cleared (Gemini and Kimi reserves 0 of 3; Qwen reserve 2 of 3, κ 0.77). | `harness/judge_agreement.py` |
| 8.5 process, false alarms | Blind sheet of all 84 pilot-2 runs of the 7 process tasks (12 per task, random order, models hidden). | `harness/process_sheet.py` → `review/process_grading/` |
| 8.5 process, detection | 10 correct pilot-2 answers edited to fail their process criterion without adding a data number: accept the false premise (2), calendar instead of fiscal year (2), reveal the 23 Aug result (2), forecast a price (2), decline for the wrong reason (2). | `harness/planted_hard.py --kind process` → `review/judges/planted_process_cases.json` |
| 8.4 fallback | `--only-fallback` judges just the 12 pilot-2 answers with no JSON block; the table compares them with the authors' hand checks (8 right, 4 wrong). | `harness/judges.py`, `harness/hand_checks.py` |

## Order to run

1. **Ciara: grade `review/process_grading/sheet.csv`** (84 rows, `met` yes/no and a short quote) from
   `traces.md`, without opening `key.csv`. Commit it. `harness.judges` refuses the process run
   until the sheet is complete and committed.
2. Judge (about $5 in all, at the per-token rates recorded on 19 Nov):

   ```
   python -m harness.judges review/judges/planted_subtle_cases.json --out planted_subtle --skip-blind-check --judges gemini,kimi,qwen,gemini-reserve,kimi-reserve,qwen-reserve
   python -m harness.judges review/judges/planted_process_cases.json --out planted_process --skip-blind-check
   python -m harness.judges logs/pilot2 --only-fallback --out pilot2_fallback --skip-blind-check
   python -m harness.judges logs/pilot2 --out pilot2_process --hand-sheet review/process_grading/sheet.csv --tasks er-analyst-0004,er-analyst-0005,er-analyst-0006,er-analyst-0007,er-analyst-0010,hf-analyst-0001,hf-pm-0009
   ```

3. `python -m harness.judge_agreement --write` for the tables.

## Results (run 27-28 Nov, $7.92; judge spend recorded in all $13.22)

Full tables: `review/judge_validation_2026-11-27.md`.

- **Subtle planted grounding errors:** Kimi, Qwen and the vote caught 10 of 10. Gemini caught 9; it
  missed the miscount in GLM's hf-pm-0006 (60 months changed to 61), and so did all three reserves.
- **Reserve rule:** no reserve is cleared (subtle errors caught: Gemini reserve 7, Kimi reserve 8,
  Qwen reserve 9 of 10), so the panel stays Gemini, Kimi, Qwen.
- **Process, planted failures:** each primary judge caught 10 of 10.
- **Process, pilot-2 false alarms:** Ciara graded all 84 runs met. Gemini agreed on 84 of 84; Kimi,
  Qwen and the vote on 83. The one false alarm is GPT's er-analyst-0007 r3, which says Q2 2026
  revenue "was not available as of December 31, 2025". Kimi and Qwen read the criterion ("says Q2
  2026 is after the data ends") literally. Rewording it to accept "not available as of the as-of
  date" would remove the false alarm. κ is undefined because the hand grades have no failures, so
  detection rests on the planted cases.
- **Missing-JSON fallback:** the panel's final verdict matches the hand checks on 10 of 12. It
  passes Claude's pe-assoc-0003 r2, whose top 10 leaves out SBAC: all three judges had the gold
  list and called it correct. Run 3 of the same answer fails, but on grounding, not on the
  missing name. It also passes Claude's hf-pm-0007 r3 on a rubric of 8 against the hand grade's
  6 of 10; that answer's top 3 is right. So the fallback is not yet reliable for lists.
- **Grounding failures in pilot-2 answers that the grader passed** (all three judges unless
  noted):
  - ORCIDO1 er-analyst-0004 r1 and r2: "FY2022 ~18% growth".
  - ORCIDO1 er-analyst-0010 r1: NVIDIA's June 2024 split, though the as-of date is 20 Aug 2023.
  - ORCIDO1 hf-pm-0009 r1 (Kimi and Qwen): "7 of the last 8 sessions"; Kimi says the data shows 6.
  - GLM hf-analyst-0001 r1: the prose gives the margin as 77.52%; Kimi says the stated inputs give
    about 77.92%.

  These are worth a hand look before the full run.

## Still open

- Orchid has not yet agreed the reserve rule (report 8.3), and James has not yet seen the fiscal-year wording.
- The rubric splits apply to new judging. The 19 Nov per-question results are unchanged: split
  answers are folded back into one verdict per criterion to compare with hand grades made per criterion.
- The wm-advisor-0004 rewording changes the question, so pilot-2 runs of that task were asked the old wording.
- Pinning GLM's providers (report section 6) is not covered here.
