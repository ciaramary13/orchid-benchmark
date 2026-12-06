# Synthetic task inputs

Made-up client and fund positions for portfolio-specific tasks. Built by
`notebooks/synthetic_books.ipynb`; rerun it to rebuild them. Only the market data
(prices, NAVs) is real and comes from the snapshot; the positions are invented.

| File | Used by | Contents |
| --- | --- | --- |
| `hf_book_2023-06-30.csv` | hf-pm-0006, hf-pm-0017 | $100m long/short equity book on 30 Jun 2023: shares per stock (negative = short) |
| `wm_taxlots_2022-12-30.csv` | wm-advisor-0004 | One taxable client's 13 lots: purchase date, shares, cost per share (CRSP close on the purchase date) |
| `wm_household_2024-12-31.csv` | later wealth tasks | A household's funds (units), stocks (shares) and cash across three accounts |

Ids (`permno`, `gvkey`, `crsp_fundno`) are the ones valid on each file's date, so gold
scripts can check the agent used the right securities.
