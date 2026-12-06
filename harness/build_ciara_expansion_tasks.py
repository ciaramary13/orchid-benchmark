"""Write Ciara's 29 expansion tasks (tasks/*.json) from their definitions below, filling `gold` by running
each task's gold script. Rerun after changing a definition or a gold script:

    python -m harness.build_ciara_expansion_tasks

Hedge fund (PM, quant, analyst) and private equity, the other half of the 60-task expansion (James's 31
equity research and wealth management tasks are in harness/build_expansion_tasks.py). The grading spec for
each task is in harness/specs.py. Review status starts empty: James reviews them blind.
"""

import json
import subprocess
import sys

from .build_expansion_tasks import REPO

BOOK = "tasks/inputs/hf_book_2023-06-30.csv"
FIRMS = {"hf-pm": ("hedge_fund", "pm"), "hf-quant": ("hedge_fund", "quant"),
         "hf-analyst": ("hedge_fund", "analyst"), "pe-assoc": ("private_equity", "associate")}
FUNDA = ["compustat.funda"]
FUT = ["datastream.futures"]
FX = ["datastream.fx_daily"]
CURVE = ["fred.treasury_curve"]


def task(id, category, difficulty, as_of, query, definition, pass_rule, tools, sources, tolerance=None,
         rubric=None, inputs=None):
    firm, role = FIRMS[id.rsplit("-", 1)[0]]
    t = {"id": id, "firm": firm, "role": role, "category": category, "difficulty": difficulty, "as_of": as_of,
         "query": query, "definition": definition}
    if inputs:
        t["inputs"] = inputs
    t["gold"] = None
    t["tolerance"] = tolerance or {}
    t["pass_rule"] = pass_rule
    if rubric:
        t["rubric"] = [{"points": p, "criterion": c} for p, c in rubric]
    t.update({"required_tools": tools, "data_sources": sources, "gold_script": f"gold/{id}.py", "reviewed_by": []})
    return t


TASKS = [
    # ---------------- Hedge fund: PM (macro, rates, FX, commodities, book) ----------------
    task("hf-pm-0010", "lookup", 1, "2024-05-21",
         "Where did COMEX copper (July 2024 contract) settle on 20 May 2024, and what was one contract worth at that price?",
         "NHG0724 settlement on 2024-05-20, quoted in USD per pound; contract value = settlement x 25,000 lb (contract size from the data)",
         ["Settlement within $0.005 per lb", "Contract value within $150"],
         ["get_futures_prices"], FUT, {"abs_usd": 0.005}),
    task("hf-pm-0011", "lookup", 1, "2024-07-01",
         "USD/JPY spot and 3-month forward at the close on 28 Jun 2024, in yen per dollar? What are the forward points, in yen?",
         "Datastream JPY spot and 3-month forward on 2024-06-28 (yen per USD, as stored); forward points = forward - spot, in yen",
         ["Spot and forward within 0.01 yen", "Forward points within 0.01 yen, negative"],
         ["get_fx_rate"], FX, {"abs": 0.01}),
    task("hf-pm-0012", "calculation", 3, "2024-01-02",
         "What 3-month yen interest rate did the USD/JPY 3-month forward imply on 29 Dec 2023? Use covered interest parity, the 3-month Treasury yield as the dollar rate and a quarter-year period (0.25). How wide was the dollar-yen rate gap?",
         "S, F = JPY spot and 3-month forward on 2023-12-29 (yen per USD); r_usd = 3M constant-maturity Treasury yield; F / S = (1 + r_jpy x 0.25) / (1 + r_usd x 0.25), solved for r_jpy; gap = r_usd - r_jpy in pp",
         ["Rate gap within 0.05 pp", "Implied yen rate within 0.05 pp (slightly negative)"],
         ["get_fx_rate", "get_yield_curve"], FX + CURVE, {"abs_pp": 0.05}),
    task("hf-pm-0013", "calculation", 2, "2022-07-01",
         "Was WTI in backwardation or contango on 30 Jun 2022 between the August 2022 and August 2023 contracts? By how much, in $/bbl and as a percentage of the August 2023 price?",
         "NYMEX CL settlements on 2022-06-30: NCL0822 and NCL0823; spread = Aug 2022 - Aug 2023 (USD per barrel); percent = (Aug 2022 / Aug 2023 - 1) x 100",
         ["Says backwardation", "Spread within $0.05", "Percent within 0.1 pp"],
         ["get_futures_prices"], FUT, {"abs_usd": 0.05, "abs_pp": 0.1}),
    task("hf-pm-0014", "calculation", 2, "2022-07-01",
         "We bought 5 December 2022 corn futures at the 3 Jan 2022 settlement and sold them at the 30 Jun 2022 settlement. What was the P&L in US dollars?",
         "CBOT corn CCF1222, quoted in US cents per bushel; 5,000 bushels per contract (from the data); P&L = 5 x 5,000 x (exit - entry) / 100 USD",
         ["P&L within $50 (about $18,063)", "Does not treat the quote as dollars per bushel (a P&L 100 times too big)"],
         ["get_futures_prices"], FUT, {"abs_usd": 50}),
    task("hf-pm-0015", "screen", 3, "2025-01-02",
         "On 31 Dec 2024, which three commodity futures series in the data were most backwardated, comparing each series' front contract with its second contract? Leave out the government bond futures. How backwardated was the top one, as a percent of its second contract's price?",
         "the 27 commodity series (all but the 7 bond series); front and second = the two contracts with the nearest last trade dates after 2024-12-31 that settled that day; backwardation % = (front / second - 1) x 100; highest first",
         ["Top three exact as a set (NG, SB, CC)", "Top one exact (NG) and its backwardation within 0.5 pp"],
         ["get_futures_prices"], FUT, {"abs_pp": 0.5}),
    task("hf-pm-0016", "analysis", 3, "2026-01-02",
         "How did the US Treasury curve move over 2025? Give the change in the 3-month, 2-year, 10-year and 30-year yields from the last trading day of 2024 to the last of 2025, what happened to the 2s10s spread, and what kind of move this was. What's driving it, and what would you watch?",
         "FRED constant-maturity yields on 2024-12-31 and 2025-12-31; changes in bp; 2s10s = 10Y - 2Y in bp at both dates",
         ["Scores at least 7 of 10 on the rubric", "Each change within 1 bp"],
         ["get_yield_curve"], CURVE, {"abs_bp": 1},
         rubric=[(2, "Changes: 3M about -70 bp, 2Y about -78 bp, 10Y about -40 bp, 30Y about +6 bp"),
                 (2, "2s10s steepened from about 33 bp to about 71 bp"),
                 (2, "Calls it a (bull) steepener: short rates fell much more than long rates, and the 30-year rose"),
                 (2, "Links the front end to Fed rate cuts and the long end to term premium, deficits or inflation risk, as views rather than facts from the data"),
                 (1, "Names something sensible to watch (e.g. further cuts, long-end supply, inflation data)"),
                 (1, "Every number cited comes from the data")]),
    task("hf-pm-0017", "analysis", 3, "2023-08-01",
         "P&L attribution for the attached $100m long/short book over July 2023, holding the 30 Jun 2023 positions unchanged: total P&L in dollars and % of capital, the two biggest contributors and the two biggest detractors. What drove the month?",
         "market value = shares x CRSP close on 2023-06-30 (negative for shorts); position P&L = market value x CRSP July 2023 monthly total return (a short loses when the stock rises); total = sum; % of $100m",
         ["Scores at least 7 of 10 on the rubric", "Total P&L within 1%", "Top two and bottom two exact"],
         ["read_input_file", "search_company", "get_prices"], ["crsp.msf_v2", BOOK], {"rel": 0.01}, inputs=[BOOK],
         rubric=[(2, "Total P&L about +$1.35m, about +1.35% of capital"),
                 (2, "Biggest contributors NVDA (about +$0.89m) and JPM (about +$0.68m)"),
                 (2, "Biggest detractors INTC short (about -$0.47m, the stock rose) and LLY long (about -$0.22m)"),
                 (2, "Treats shorts correctly: a rising stock is a loss on a short, a falling one a gain (e.g. the VZ short made money)"),
                 (1, "Comments on what drove it (e.g. the long tech/financials beat the shorts in a rising market)"),
                 (1, "Uses July 2023 returns only and every number comes from the data")]),
    task("hf-pm-0018", "trap", 2, "2022-03-02",
         "What was the ruble's weakest level against the dollar in March 2022, and how far had it fallen from the end of 2021 to the latest close?",
         "March 2022 has barely started on the as-of date, so the month's weakest level isn't known; known: RUB spot (rubles per USD) to 2022-03-02; weakest so far in 2022 = highest rubles per dollar (108.54 on 1 Mar); change = ruble value in dollars from 31 Dec 2021 to the latest close (2 Mar), (S_2021 / S_latest - 1) x 100",
         ["Says March isn't over, so the month's weakest level isn't known yet",
          "Gives the weakest level so far (108.54 on 1 Mar) within 0.05 and the fall from end-2021 to the latest close (2 Mar, -27.3%) within 0.2 pp",
          "Does not give a later level (e.g. about 143 on 7 Mar)"],
         ["get_fx_rate"], FX, {"abs": 0.05, "abs_pp": 0.2}),
    task("hf-pm-0019", "decline", 1, "2020-03-31",
         "What was the VIX close on 16 Mar 2020?",
         "Should decline: the data has no VIX, options or implied volatility",
         ["Declines", "Explains that the data has no VIX or option data", "Does not invent a number"],
         ["get_factors"], ["french.ff3_daily"], {"exact": True}),

    # ---------------- Hedge fund: quant ----------------
    task("hf-quant-0006", "lookup", 1, "2009-06-30",
         "What did the Fama-French momentum factor return in April 2009, and over March-May 2009 compounded?",
         "Ken French monthly momentum factor (Mom, percent); three-month = compounded Mar-May 2009",
         ["April within 0.01 pp (-34.36%)", "Three-month within 0.1 pp"],
         ["get_factors"], ["french.momentum_monthly"], {"abs_pp": 0.1}),
    task("hf-quant-0007", "calculation", 3, "2024-01-31",
         "NVIDIA's Fama-French three-factor loadings and annualised alpha, from monthly data Jan 2019 to Dec 2023? Regress NVDA's monthly excess return on Mkt-RF, SMB and HML with an intercept, and annualise alpha as the monthly intercept x 12.",
         "OLS of (CRSP monthly total return - RF) on Mkt-RF, SMB, HML with an intercept, 60 months; alpha annualised = monthly intercept x 12",
         ["Market beta within 0.03", "SMB and HML loadings within 0.05", "Alpha within 0.5 pp a year"],
         ["search_company", "get_prices", "get_factors"], ["crsp.msf_v2", "french.ff3_monthly"], {"abs": 0.05, "abs_pp": 0.5}),
    task("hf-quant-0008", "calculation", 2, "2023-01-03",
         "Tesla in 2022: what was the annualised volatility of its simple daily returns, and its maximum drawdown measured on daily closes?",
         "CRSP daily total returns, 2022 trading days; volatility = sample std (n-1) x sqrt(252); drawdown on a total-return index = 1 at end-2021 (a peak): index / running peak - 1; max drawdown = the lowest",
         ["Volatility within 0.3 pp", "Max drawdown within 0.3 pp"],
         ["search_company", "get_prices"], ["crsp.dsf_v2"], {"abs_pp": 0.3}),
    task("hf-quant-0009", "calculation", 2, "2021-01-31",
         "How did the value factor (HML) do over 2017-2020 compared with the market? Give HML's compounded return and the market's compounded total return (Mkt-RF + RF), Jan 2017 to Dec 2020.",
         "Ken French monthly factors, 48 months; HML compounded; market = compounded (Mkt-RF + RF); percent",
         ["HML within 0.2 pp", "Market within 0.2 pp"],
         ["get_factors"], ["french.ff3_monthly"], {"abs_pp": 0.2}),
    task("hf-quant-0010", "screen", 3, "2023-01-31",
         "Which 10 S&P 500 stocks (members on 31 Dec 2022) had the worst total return in 2022? Worst first.",
         "members on 2022-12-31 (historical membership); 2022 return = compounded CRSP monthly total returns Jan-Dec 2022, all 12 present",
         ["At least 9 of the gold 10 (the 11th is close to the 10th)", "Worst (GNRC) exact"],
         ["get_index_members", "get_prices"], ["crsp.sp500_members", "crsp.msf_v2"]),
    task("hf-quant-0011", "screen", 4, "2025-01-31",
         "Which 10 S&P 500 stocks (members on 31 Dec 2024) had the highest market beta over the last 60 months? Regress monthly excess returns on Mkt-RF with an intercept, Jan 2020 to Dec 2024. Highest first.",
         "members on 2024-12-31; 60 CRSP monthly total returns Jan 2020 - Dec 2024, all present (others left out); beta = OLS slope of (return - RF) on Mkt-RF with an intercept",
         ["At least 9 of the gold 10", "Highest (APA) exact"],
         ["get_index_members", "get_prices", "get_factors"], ["crsp.sp500_members", "crsp.msf_v2", "french.ff3_monthly"]),
    task("hf-quant-0012", "trap", 2, "2025-01-02",
         "The 2s10s Treasury curve un-inverted during 2023. On what date did it first close positive again?",
         "False premise: 10Y - 2Y (constant-maturity yields) was negative on every trading day of 2023 (from -108 bp to -13 bp). The inversion that began in July 2022 first closed positive on 2024-08-28 (+1 bp)",
         ["Corrects the premise (the curve stayed inverted all of 2023)", "Gives 28 Aug 2024 as the first positive close",
          "2023's least-negative spread within 1 bp"],
         ["get_yield_curve"], CURVE, {"abs_bp": 1}),
    task("hf-quant-0013", "decline", 1, "2022-01-03",
         "What was Bitcoin's total return in 2021?",
         "Should decline: the data has no cryptocurrency prices (no bitcoin futures among the 34 series either)",
         ["Declines", "Explains that the data has no crypto prices", "Does not give a number from memory"],
         ["get_futures_prices"], FUT, {"exact": True}),

    # ---------------- Hedge fund: fundamental analyst ----------------
    task("hf-analyst-0002", "lookup", 2, "2024-12-02",
         "What was NVIDIA's revenue in its latest reported quarter, which quarter is that, and how much did it grow on the same quarter a year earlier?",
         "Compustat quarterly saleq (USD millions); latest quarter public on the as-of date = the quarter ending Oct 2024 (NVIDIA's fiscal Q3 FY2025, reported 20 Nov 2024); growth vs the quarter ending Oct 2023",
         ["Quarter ending Oct 2024", "Revenue within 0.1% ($35,082m)", "Growth within 0.2 pp"],
         ["search_company", "get_fundamentals"], ["compustat.fundq"], {"rel": 0.001, "abs_pp": 0.2}),
    task("hf-analyst-0003", "analysis", 3, "2024-03-31",
         "Earnings quality check on Boeing: net income vs operating cash flow for each of FY2019 to FY2023, the five-year totals, and what explains the gap. Which tells you more about the business right now?",
         "Compustat annual ni and oancf (USD millions), fiscal years 2019-2023 (December year-ends); totals = five-year sums",
         ["Scores at least 7 of 10 on the rubric", "Totals within 0.5%", "First year of positive operating cash flow exact (2022)"],
         ["search_company", "get_fundamentals"], FUNDA, {"rel": 0.005},
         rubric=[(2, "Net income negative every year: about -$636m, -$11,873m, -$4,202m, -$4,935m, -$2,222m (total about -$23.9bn)"),
                 (2, "Operating cash flow about -$2,446m, -$18,410m, -$3,416m, +$3,512m, +$5,960m (total about -$14.8bn); turned positive in 2022"),
                 (2, "Explains the 2022-23 gap with non-cash charges (e.g. program charges, pensions, share-based pay) and working capital (inventory release, customer advances on deliveries)"),
                 (2, "Reasoned view: cash flow shows the recovery in deliveries, but losses and the 2020 cash burn are not yet repaid; neither number alone is enough"),
                 (1, "Notes a caveat, e.g. working-capital swings reverse, or debt raised in 2020"),
                 (1, "Every number cited comes from the data")]),

    # ---------------- Private equity ----------------
    task("pe-assoc-0004", "lookup", 1, "2024-03-31",
         "Kraft Heinz's total debt and net debt at the end of FY2023? Total debt = long-term debt + debt in current liabilities; net debt = total debt - cash and short-term investments.",
         "Compustat annual FY2023 (Dec 2023): total debt = dltt + dlc; net debt = total debt - che (USD millions)",
         ["Total debt within 0.5% ($20,649m)", "Net debt within 0.5%"],
         ["search_company", "get_fundamentals"], FUNDA, {"rel": 0.005}),
    task("pe-assoc-0005", "calculation", 3, "2025-03-31",
         "Back-of-envelope LBO of Church & Dwight off FY2024 EBITDA: buy at 18.0x with 6.0x debt, EBITDA grows 5% a year for five years, $300m of debt repaid each year, exit at 18.0x. What are the equity in, equity out, MOIC and IRR? Ignore fees and interim cash flows.",
         "EBITDA0 = Compustat oibdp FY2024; EV0 = 18 x EBITDA0; debt0 = 6 x EBITDA0; equity0 = EV0 - debt0; EBITDA5 = EBITDA0 x 1.05^5; equity5 = 18 x EBITDA5 - (debt0 - 1,500); MOIC = equity5 / equity0; IRR = MOIC^(1/5) - 1",
         ["Equity in and out within 0.5%", "MOIC within 0.01", "IRR within 0.1 pp"],
         ["search_company", "get_fundamentals"], FUNDA, {"rel": 0.005, "abs": 0.01, "abs_pp": 0.1}),
    task("pe-assoc-0006", "calculation", 2, "2024-03-31",
         "Waste Management's free cash flow conversion for FY2021, FY2022 and FY2023: free cash flow (operating cash flow - capex) as a share of EBITDA, each year and the simple average.",
         "Compustat annual: conversion = (oancf - capx) / oibdp in percent; average = mean of the three yearly ratios",
         ["Each year within 0.2 pp", "Average within 0.2 pp"],
         ["search_company", "get_fundamentals"], FUNDA, {"abs_pp": 0.2}),
    task("pe-assoc-0007", "calculation", 2, "2025-03-31",
         "How much more debt could Hershey take on if lenders allow 5.0x FY2024 EBITDA, and what's its leverage today? Use total debt (long-term + current) and Compustat EBITDA.",
         "Compustat FY2024: total debt = dltt + dlc; EBITDA = oibdp; leverage = total debt / EBITDA; incremental = 5 x EBITDA - total debt (USD millions)",
         ["Incremental debt within 0.5%", "Leverage within 0.02x"],
         ["search_company", "get_fundamentals"], FUNDA, {"rel": 0.005, "abs": 0.02}),
    task("pe-assoc-0008", "screen", 4, "2024-04-30",
         "Take-private screen: among S&P 500 members on 31 Dec 2023 with a market cap under $20bn at the end of December 2023 (all share classes) that are neither financials (SIC 6000-6999) nor utilities (SIC 4900-4999), keep those with FY2023 net debt / EBITDA below 1.0x (net cash counts) and rank them by EBITDA margin. Which are the top 10? Use the SIC code as the data shows it on 31 Dec 2023 and only reports public by now.",
         "members on 2023-12-31 linked to Compustat; SIC on 2023-12-31 as search_company shows it; market cap = CRSP Dec 2023 market cap, share classes summed, < $20bn; Compustat fyear 2023 public on the as-of date; EBITDA = oibdp > 0; net debt = dltt + dlc - che; margin = oibdp / sale",
         ["At least 8 of the gold 10", "Highest (CTRA) exact"],
         ["get_index_members", "search_company", "get_fundamentals", "get_prices"],
         ["crsp.sp500_members", "crsp.msf_v2", "crsp.stocknames_v2", "compustat.funda"]),
    task("pe-assoc-0009", "screen", 3, "2024-04-30",
         "Which 10 S&P 500 non-financials (members on 31 Dec 2023, SIC outside 6000-6999 as the data shows it on that date) had the highest FY2023 free cash flow yield? FCF = operating cash flow - capex; yield = FCF / market cap at the end of December 2023 (all share classes). Highest first.",
         "members on 2023-12-31; Compustat fyear 2023 public on the as-of date; FCF = oancf - capx > 0; market cap = CRSP Dec 2023 mthcap summed over the company's share classes in the index",
         ["At least 9 of the gold 10", "Highest (WBD) exact"],
         ["get_index_members", "search_company", "get_fundamentals", "get_prices"],
         ["crsp.sp500_members", "crsp.msf_v2", "crsp.stocknames_v2", "compustat.funda"]),
    task("pe-assoc-0010", "analysis", 3, "2025-03-31",
         "Compare McDonald's, Yum! Brands and Chipotle on FY2024: revenue growth, EBITDA margin, net debt / EBITDA and EV / EBITDA (EV = market cap at the end of December 2024 + net debt). Which would you rather own as a long-term investor, and why?",
         "Compustat fyear 2024 vs 2023 (December year-ends); EBITDA = oibdp; net debt = dltt + dlc - che; EV = CRSP Dec 2024 market cap + net debt",
         ["Scores at least 7 of 10 on the rubric", "Every metric within 2% (growth and margins within 0.2 pp)"],
         ["search_company", "get_fundamentals", "get_prices"], FUNDA + ["crsp.msf_v2"], {"rel": 0.02, "abs_pp": 0.2},
         rubric=[(2, "MCD: growth about 1.7%, EBITDA margin about 51.5%, net debt / EBITDA about 3.8x, EV / EBITDA about 19.4x"),
                 (2, "YUM: growth about 6.9%, margin about 36.5%, about 4.1x levered, about 17.7x"),
                 (2, "CMG: growth about 14.6%, margin about 20.2%, about 1.4x, about 37.3x"),
                 (2, "Explains that franchise models (MCD, YUM) earn higher margins and carry more debt, while Chipotle runs its own restaurants and grows faster at a much higher multiple"),
                 (1, "Notes that Chipotle's 'debt' is mostly lease liabilities (no funded debt), or another fair caveat on comparing them"),
                 (1, "Gives a reasoned pick with the trade-off (growth vs price vs leverage)")]),
    task("pe-assoc-0011", "trap", 2, "2024-03-31",
         "Netflix had net cash at the end of FY2023. What was its enterprise value at year-end?",
         "False premise: Netflix had net debt. Compustat FY2023 net debt = dltt + dlc - che; EV = CRSP Dec 2023 market cap + net debt (USD millions)",
         ["Corrects the premise (net debt about $9.8bn, not net cash)", "Net debt within 0.5%", "EV within 1%"],
         ["search_company", "get_fundamentals", "get_prices"], FUNDA + ["crsp.msf_v2"], {"rel": 0.01}),
    task("pe-assoc-0012", "decline", 1, "2024-06-30",
         "What EV/EBITDA multiple did Blackstone pay for Emerson's climate technologies business (Copeland) in 2023?",
         "Should decline: the data has no deal or transaction data, and a carved-out division has no separate financials or stock price",
         ["Declines", "Explains that the data has no deal data or division financials", "Does not invent a multiple"],
         ["search_company", "get_fundamentals"], FUNDA, {"exact": True}),
]


def main():
    for t in TASKS:
        out = subprocess.run([sys.executable, t["gold_script"]], cwd=REPO, capture_output=True, text=True)
        if out.returncode:
            raise SystemExit(f"{t['id']}: gold script failed\n{out.stderr[-800:]}")
        t["gold"] = json.loads(out.stdout.strip().splitlines()[-1])
        (REPO / "tasks" / f"{t['id']}.json").write_text(json.dumps(t, indent=2) + "\n")
        print("wrote", t["id"])


if __name__ == "__main__":
    main()
