# Cross-checks

Evidence that snapshot files agree with an independent source. Nothing here is read by the tools or gold scripts.

## `13f_thomson_vs_sec.csv`

Our Thomson Reuters 13F summary (`snapshot_raw/tfn_13f_summary_sp500.parquet`) next to Ciara's rescrape of the
same filings from SEC EDGAR, one row per stock-quarter: 32,609 stock-quarters, 810 stocks, 2013 Q2 – 2024 Q4.
Built by section 4 of `notebooks/holdings13f_pull.ipynb`.

| Column | Meaning |
| --- | --- |
| `permno`, `gvkey`, `rdate` | Stock, company, quarter-end |
| `coverage_flag` | Our flag for the row: `ok`, `not_trading`, `coverage_gap` |
| `n_holders`, `inst_shares` | Thomson: number of 13F filers holding the stock, shares they held |
| `n_holders_sec`, `inst_shares_sec` | SEC rescrape, same measures |
| `holders_ratio`, `shares_ratio` | Thomson ÷ SEC |

How the SEC side was made comparable: original filings (`13F-HR`) only, the first one per filer (CIK) and
quarter; amendments dropped; the first 8 digits of each CUSIP mapped to our universe stocks.

**Result:**
- Holder counts track closely (correlation 0.993). Thomson shows a median 7.7% more holders and 5.5% more shares than the SEC originals.
- The shares correlation is 0.47 only because of a few SEC filing typos (e.g. one filer reported 144.8 billion Noble Corp shares). It rises to 0.993 without the 10 stock-quarters where SEC holdings exceed shares outstanding.

**What it changed in the snapshot:**
- 13F data now counts as public **60 days** after quarter-end, not 45. Only 87.6% of managers file within the 45-day legal deadline; 96.6% have filed by day 60.
- `coverage_flag` was added to both 13F files.

## `ciara_13f/`: the SEC side of the comparison

Ciara's rescrape of the original 13F filings from SEC EDGAR: 47 quarterly Parquet files, 2013 Q2 – 2024 Q4,
about 580 MB in total. Public SEC data. In the repo since 31 Oct 2026 so the cross-check can be rerun from
a clone; `ciara_13f_SHA256.txt` lists each file's SHA-256 checksum. Section 4 of
`notebooks/holdings13f_pull.ipynb` reads this folder (or `../crosscheck/ciara_13f/` next to the repo, where
older copies kept it) and skips itself if neither is there.
