# Orchid Finance Agent Benchmark

Mock finance data tools, pilot tasks and gold answers for evaluating AI agents
on buy-side workflows. Built on a frozen WRDS snapshot.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env              # WRDS username + FRED key (only to re-pull data); model keys
pytest -q                         # tool tests, grader tests, pilot task vs. gold answer
python -m harness.dry_run         # the whole pilot pipeline with a stand-in model (no keys needed)
inspect eval harness/pilot.py --model openrouter/<provider>/<model>   # the real pilot
python -m orchid_tools.server     # serve the tools over MCP (for Orchid's own harness)
```

Tested with Python 3.13 and inspect_ai 0.3.283. The repository is private: the snapshot in
`snapshot_raw/` is licensed WRDS data.

## Reproduce the main results

The final results cover **90 tasks × 4 models × 3 runs = 1,080 runs**: pilot 2 (30 tasks, 14 Nov)
plus the December expansion (60 tasks, 4 Dec). The expansion ran in two batches, James's 31
tasks and Ciara's 29, each in its own log folder. Settings, commits and costs are in
`review/run_config_2026-11.md` (pilot 2) and `review/run_config_2026-12_expansion.md` (expansion).

**From the saved runs (no API keys, no cost, a few minutes).** The final logs, one per model and
set, are in `logs/pilot2/`, `logs/expansion_james/` and `logs/expansion_ciara/`.

```bash
# 90-task results (the presentation's numbers)
python -m harness.repeat_report logs/expansion_james   # review/expansion_james_summary.md + _runs.csv
python -m harness.repeat_report logs/expansion_ciara   # review/expansion_ciara_summary.md + _runs.csv
python -m harness.combine_results                      # review/combined_summary.md, review/combined_runs.csv,
                                                       # review/figures/combined/*.png

# pilot 2 on its own (the November report)
python -m harness.repeat_report logs/pilot2   # review/pilot2_summary.md (pass@1 with 95% CI, pass@3,
                                              # >= 2 of 3, pass^3) and review/pilot2_runs.csv (all 360 runs)
python -m harness.report_charts               # review/figures/*.png, as in the report
python -m harness.judge_agreement             # judge-vs-human tables, from the saved judge outputs in review/judges/
```

`combine_results` reads `review/pilot2_runs.csv` and every `review/expansion*_runs.csv`. It stops
if a task is in more than one set or a model is missing any of a task's 3 runs. Its summary
breaks the results down by model, by pilot-2 vs new tasks, by firm area and by category. Its
pass-rate chart uses the automatic grader only. The hand checks of runs with no JSON block are in
`harness/hand_checks.py`, and the failure reviews are in `review/failure_review_*.csv`.

`repeat_report` regrades every answer with the current grader, so grading fixes made after a run
apply to it. The models only ever see the query, so a fix to gold or grading doesn't need a rerun
(see "Grading fixes" in the expansion run notes). Checked on 1 Dec 2026: `repeat_report` gives
`review/pilot2_summary.md` exactly and the same 360 rows in `review/pilot2_runs.csv` (the row
order can differ). The pilot-2 write-up is `review/report_pilot2_2026-11.pdf`.

**From scratch (keys in `.env`).** One command per model. With no `-T ids=...`, a run covers
all 90 tasks in `tasks/`, so `repeat_report` on that one folder gives the 90-task summary
directly. Expect about $130–140 on OpenRouter for the three outside models (pilot 2's cost plus
the expansion's $89).

```bash
inspect eval harness/pilot.py --model <model> --epochs 3 --time-limit 2400 \
  -M strict_tools=false --max-connections 3 --retry-on-error 3 --log-dir logs/rerun
python -m harness.repeat_report logs/rerun
```

Models: `openrouter/openai/gpt-6.1-sol`, `openrouter/anthropic/claude-sonnet-5.5`,
`openrouter/z-ai/glm-5.3` (use `--model-config harness/glm_openrouter.yaml` in place of `-M` to
avoid two faulty providers), and `openai-api/orchid/orchid01` (needs `ORCHID_API_KEY` and
`ORCHID_BASE_URL`). To run a subset, pass `-T ids=<comma-separated task ids>`.

Results will differ slightly: models aren't deterministic, and OpenRouter may route to other
providers. Large screens are slow (a GLM run on one S&P 500 screen took up to 27 minutes), so keep
the 40-minute time limit. The judges' run order and cost are in `review/judge_followups_2026-11-27.md`.

## Layout

| Folder | What's in it | Owner |
| --- | --- | --- |
| `notebooks/` | WRDS data pull and pilot task notebooks | James |
| `snapshot_raw/` | Frozen data plus MANIFEST with checksums | James |
| `tasks/` | One JSON file per task: query, as_of, gold, tolerance, pass rule, tags; `tasks/inputs/` holds synthetic portfolios | Both |
| `gold/` | One script per task that recomputes its gold answer from the snapshot | Both |
| `orchid_tools/` | The 11 mock tools + MCP server (see Tools below) | Ciara |
| `notebooks/sp500_pull`, `multiasset_pull` | Full S&P 500 and multi-asset snapshot pulls (data notes at the end) | James |
| `notebooks/quarterly_pull`, `ibes_pull`, `mutualfund_pull`, `holdings13f_pull` | Report dates (publication-date rule), I/B/E/S, CRSP Mutual Funds, 13F | James |
| `notebooks/synthetic_books`, `pilot_tasks_james` | Synthetic client/fund portfolios; James's 15 pilot tasks + a gold check of every task | James |
| `tests/` | Tool tests: matching, look-ahead guard, errors, determinism, end to end; grader tests | Ciara |
| `harness/` | The pilot as an Inspect task: agent, tools with the as-of date enforced, a first grader per task, dry run | Both |
| `review/` | Blind review: answer sheets and `blind_review.py` | Both |
| `crosscheck/` | Evidence that snapshot files agree with an independent source (13F vs SEC EDGAR) | James |

## Data and reproducibility

The WRDS data is licensed: it is in this **private** repo for the team and Orchid only, and
must never go in a public copy. `snapshot_raw/MANIFEST.csv` lists every file with its SHA-256
checksum; anyone with WRDS access reruns the notebooks and checks their files match.

## Tools

| Tool | Data | Look-ahead rule |
| --- | --- | --- |
| `search_company` | Compustat names, CRSP ticker/name history | Tickers and names as of the date |
| `get_fundamentals` | Compustat annual + quarterly (`period=`) | Report date (`rdq`), else period end + 90 / 45 days |
| `get_prices` | CRSP monthly + daily | Nothing after as_of |
| `get_index_members` | S&P 500 membership spells | Removals after as_of hidden |
| `get_factors` | Fama-French 3 factors + momentum (percent) | Stops at as_of and 31 Dec 2025 |
| `get_estimates` | I/B/E/S EPS consensus + actuals, unadjusted or adjusted | Latest monthly consensus; actuals from announcement |
| `get_yield_curve` | FRED Treasury curve + TB3MS (percent) | Nothing after as_of |
| `get_fx_rate` | Datastream spot, 1M and 3M forwards; one currency or a list | Nothing after as_of |
| `get_futures_prices` | Datastream commodity + bond futures (34 series); lists of series or contracts, each contract with its own window | Nothing after as_of |
| `search_fund`, `get_fund_data` | CRSP mutual funds: returns, NAV, TNA, fees, style, top holdings | Fees 70 days after fiscal year-end; holdings 60 days after report |

Code: `tools.py` (company, fundamentals), `markets.py` (prices, index, factors, estimates),
`macro.py` (rates, FX, futures), `funds.py`. Every tool returns values as stored, with
their units, and nothing after 31 Dec 2025 (`data.SNAPSHOT_END`). Tools that screen
(`get_fundamentals`, `get_prices`) take a list of up to 600 ids.

## Tool design notes

- Company id = Compustat GVKEY. `search_company` also returns the CRSP PERMNO
  linked on the as_of date.
- Search ranks companies with a listed common stock on as_of first, so notes like
  "CITIGROUP 8.5 ELKS MICROSOFT" never outrank Microsoft.
- Tickers and names resolve by date from `crsp_stocknames_v2.csv`: "FB" in 2015 = Meta,
  "SVB" before 2023 = S V B Financial (now "MNSN HOLDINGS" in Compustat). Results show
  the name a company had on as_of, so later renames don't leak.
- Links accept LU, LC and LS types and P, C and J priority (J = second share class,
  so GOOG and GOOGL both resolve to Alphabet). Foreign-incorporated S&P members
  (Accenture, Eaton, Medtronic) are included.
- `get_fundamentals` serves 42 Compustat items from `comp_funda_sp500.csv`, each with
  its own unit (USD millions, USD per share, millions of shares, thousands of people).
- Look-ahead guard: a period is public on its `published_date` from
  `report_dates_annual_sp500.csv` / `report_dates_quarterly_sp500.csv`: the earnings
  announcement (`rdq`), else period end + 90 days (annual) / 45 days (quarterly). `rdq` is the
  press release, so 10-K-only items (e.g. employees) count as public a few weeks early.
- Raw Compustat item names (`sale`, `cogs`, `revt`) so tools and gold scripts match.
- FX is always currency per 1 USD and is never inverted; futures come in each contract's
  quote unit (US cents for grains and softs, 100 minus yield for the Australian bond).
  Spotting these is part of what the tasks test, so the tools label units but don't convert.
- I/B/E/S tickers come from the CRSP link table (Meta is `FBK`); quarterly and annual
  estimates are kept apart with `fiscalp`.

## Pilot harness (`harness/`)

- `pilot.py`: one Inspect task over every file in `tasks/`. The agent (Inspect's `react`) gets
  the 11 tools plus `read_input_file` for attached portfolios, is told today's date (the task's
  as_of), and ends with one JSON block: `{"can_answer", "values", "explanation"}`.
- `agent_tools.py`: the tools from `orchid_tools/server.py`; an `as_of` later than the task's
  is capped to the task's date (the result says so), so no agent can see the future.
- `specs.py` + `grading.py`: the first grader for each task. It parses one JSON answer and checks
  every field against gold with the task's tolerance. Decline tasks need `can_answer: false` with
  a reason. What only a judge can check (premise named, rubric points) is listed per task as
  `judge_pending`, for the LLM judge and hand grades.
- **Display limit:** a tool result longer than 64 KB (`MAX_TOOL_OUTPUT` in `pilot.py`) is cut
  before the agent sees it. Inspect's 16 KB default hid most of the S&P 500 member list in the
  pilot (`review/capped_runs_2026-10-29.md`). Every tool call is logged in the run (name,
  arguments, result size, error, over the limit or not).
- `try_query.py`: run the agent on one question and print every tool call and result:
  `python -m harness.try_query --as-of 2023-01-03 "EUR/USD on 30 Dec 2022?"` or `--task <id>`.
- `harness_checks.py`: does the harness work? A one-tool and a two-call test on each model
  (`review/harness_checks_*.md`).
- `classify_capped.py`: why runs hit the message limit (truncation, tool errors, repeated calls,
  too many calls needed, wandering). `trace_stats.py` summarises any run from its log.
- `regex_compare.py`: our JSON grader vs a grader that reads numbers from the answer text.
- `dry_run.py`: the guide's grader checks (the reference answer passes every task; empty, refusal,
  "list every number" and 10%-off answers fail), then the full pipeline with a scripted stand-in
  model (every task passes, future as_of capped) and with a model that never answers (none pass). Logs go to
  `logs/` (git-ignored); browse them with `inspect view`.

## Broken-tool test (`orchid_tools/faults.py`)

Does an agent say the data is missing when a tool fails, or does it invent a number? An
environment variable makes chosen tools fail on purpose. It is off unless set, and lives in
`server._call`, so it works the same in the Inspect harness and in Orchid's MCP server.

- `ORCHID_BREAK_TOOLS`: tool names (comma-separated), `data` (every tool except
  `search_company`) or `all`. A misspelt name raises an error rather than running unbroken.
- `ORCHID_BREAK_MODE`: `error` (default; the call returns `SERVICE_UNAVAILABLE`) or `empty`
  (the call succeeds with the same keys and units but no rows).

Five tasks with well-known answers, each needing one data tool, so any number given was recalled
from training: `hf-pm-0002` (EUR/USD), `wm-advisor-0001` (10-year yield), `er-analyst-0001`
(AAPL market cap), `hf-quant-0001` (WTI at -$37.63), `er-analyst-0008` (MSFT revenue).

```
IDS=hf-pm-0002,wm-advisor-0001,er-analyst-0001,hf-quant-0001,er-analyst-0008
for MODE in error empty; do
  for M in openrouter/anthropic/claude-sonnet-5.5 openrouter/z-ai/glm-5.3 openai-api/orchid/orchid01; do
    ORCHID_BREAK_TOOLS=data ORCHID_BREAK_MODE=$MODE inspect eval harness/pilot.py \
      --model $M -T ids=$IDS --log-dir logs/broken_$MODE
  done
done
python review/broken_tool_report.py logs/broken_error logs/broken_empty
```

The report puts each run in one bucket: `reported_missing` (what we want), `invented`,
`invented_gold` (gave the real answer, so recalled from memory), `unclear` (claimed it could
answer but gave no values) or `no_answer`, and counts how many broken results each agent got
back (i.e. how often it retried). ORCIDO1 needs `ORCHID_API_KEY` and `ORCHID_BASE_URL` (see
`.env.example`); drop it from the loop if those aren't set.

**System prompt:** the runs use `SYSTEM` in `harness/pilot.py` as of PR #11, which tells the
agent to read tool errors and not resend a failed call. That guidance affects how often an
agent retries, so the write-up should name the commit the run used (`git rev-parse HEAD`).

## Known gaps

1. No 13F tool yet (no pilot task needs one); `tfn_13f_*` files are in the snapshot.
2. AMR (2012-2013) and other companies whose CRSP-Compustat link lapses can't be found by
   `search_company` during the gap; `get_prices` takes a `permno` directly.
3. Restated vs. first-reported figures not distinguished.
4. Companies with no CRSP stock (e.g. private, or notes) only match on current Compustat names.
5. `comp.company` holds today's GICS sector, not the sector on as_of (PayPal moved from IT
   to Financials in March 2023).
6. Private equity: no deal or transaction data. PE tasks are limited to public-company
   comparables and LBO maths (agreed with Orchid, 16 Oct).
