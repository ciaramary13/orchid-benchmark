# Orchid Finance Agent Benchmark

Mock finance data tools, pilot tasks and gold answers for evaluating AI agents
on buy-side workflows. Built on a frozen WRDS snapshot.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env              # add your WRDS username (only needed to pull data)
# copy the WRDS pull files (CSV/ZIP) into snapshot_raw/; they are git-ignored
pytest -q                         # tool tests, incl. pilot task vs. gold answer
python -m orchid_tools.server     # serve the tools over MCP (for Inspect)
```

## Layout

| Folder | What's in it | Owner |
| --- | --- | --- |
| `notebooks/` | WRDS data pull and pilot task notebooks | James |
| `snapshot_raw/` | Frozen data (git-ignored) plus MANIFEST with checksums | James |
| `tasks/` | One JSON file per task: query, as_of, gold, tolerance, pass rule, tags; `tasks/inputs/` holds synthetic portfolios | Both |
| `gold/` | One script per task that recomputes its gold answer from the snapshot | Both |
| `orchid_tools/` | The mock tools (`search_company`, `get_fundamentals`) + MCP server | Ciara |
| `notebooks/sp500_pull`, `multiasset_pull` | Full S&P 500 and multi-asset snapshot pulls (data notes at the end) | James |
| `notebooks/quarterly_pull`, `ibes_pull`, `mutualfund_pull`, `holdings13f_pull` | Report dates (publication-date rule), I/B/E/S, CRSP Mutual Funds, 13F | James |
| `notebooks/synthetic_books`, `pilot_tasks_james` | Synthetic client/fund portfolios; James's 15 pilot tasks + a gold check of every task | James |
| `tests/` | Tool tests: matching, look-ahead guard, errors, determinism, end to end | Ciara |

## Data and reproducibility

WRDS data cannot be redistributed, so it is never committed. `snapshot_raw/MANIFEST.csv`
lists every file with its SHA-256 checksum; anyone with WRDS access reruns the
notebooks and checks their files match.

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
- Look-ahead guard: annual data counts as public 90 days after fiscal year end
  (`ANNUAL_PUBLICATION_LAG_DAYS`). Report dates are now pulled: `report_dates_annual_sp500.csv`
  and `report_dates_quarterly_sp500.csv` give a `published_date` per row (`rdq`, with 90/45-day
  fallback); the tools should switch to them (rule to confirm, James + Ciara).
- Raw Compustat item names (`sale`, `cogs`, `revt`) so tools and gold scripts match.

## Known gaps

1. Report dates: pulled 16 Oct (`quarterly_pull.ipynb`); `get_fundamentals` still uses the
   90-day rule until it reads `published_date`.
2. Restated vs. first-reported figures not distinguished.
3. Companies with no CRSP stock (e.g. private, or notes) only match on current Compustat names.
4. Private equity: no deal or transaction data. PE tasks are limited to public-company
   comparables and LBO maths (agreed with Orchid, 16 Oct).
