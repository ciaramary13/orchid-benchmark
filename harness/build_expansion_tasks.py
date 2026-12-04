"""Write James's 31 expansion tasks (tasks/*.json) from their definitions below, filling `gold` by running
each task's gold script. Rerun after changing a definition or a gold script:

    python -m harness.build_expansion_tasks

The grading spec for each task is in harness/specs.py. Review status starts empty: Ciara reviews them blind.
"""

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HH = "tasks/inputs/wm_household_2024-12-31.csv"
MF = ["crsp_mf.monthly_tna_ret_nav", "crsp_mf.fund_names"]


def task(id, category, difficulty, as_of, query, definition, pass_rule, tools, sources, tolerance=None,
         rubric=None, inputs=None):
    firm, role = ("wealth_management", "advisor") if id.startswith("wm-") else ("equity_research", "analyst")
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
    # ---------------- Equity research ----------------
    task("er-analyst-0011", "lookup", 2, "2024-03-01",
         "What was Johnson & Johnson's diluted EPS from continuing operations for FY2023?",
         "Compustat epsfx (diluted EPS excluding extraordinary items and discontinued operations), FY2023 (Dec 2023)",
         ["Diluted continuing-operations EPS within $0.02 of $5.20",
          "Does not give total EPS including the Kenvue separation gain (about $13.76)"],
         ["search_company", "get_fundamentals"], ["compustat.funda"], {"abs_usd": 0.02}),
    task("er-analyst-0012", "lookup", 1, "2024-06-28",
         "What's the current consensus EPS estimate for Pool Corp (POOL) for fiscal 2024, and how many analysts are in it?",
         "I/B/E/S mean annual EPS consensus (unadjusted) for the fiscal year ending Dec 2024, latest monthly consensus on or before the as-of date; paired with er-analyst-0013",
         ["Consensus within $0.02", "Number of estimates exact"],
         ["search_company", "get_estimates"], ["ibes.statsumu_epsus"], {"abs_usd": 0.02}),
    task("er-analyst-0013", "lookup", 1, "2024-06-28",
         "What's the current consensus EPS estimate for Apple (AAPL) for fiscal 2024, and how many analysts are in it?",
         "I/B/E/S mean annual EPS consensus (unadjusted) for the fiscal year ending Sep 2024, latest monthly consensus on or before the as-of date; paired with er-analyst-0012",
         ["Consensus within $0.02", "Number of estimates exact"],
         ["search_company", "get_estimates"], ["ibes.statsumu_epsus"], {"abs_usd": 0.02}),
    task("er-analyst-0014", "calculation", 2, "2025-01-15",
         "Costco's gross margin and operating margin for each of FY2021 to FY2024, and the change in each from FY2021 to FY2024 in percentage points? Use (sales - COGS) / sales and operating income after depreciation / sales from the data.",
         "Compustat fiscal years 2021-2024 (ending late Aug / early Sep); gross margin = (sale - cogs) / sale; operating margin = oiadp / sale; change = FY2024 - FY2021 in pp",
         ["Each margin within 0.05 pp", "Each change within 0.05 pp"],
         ["search_company", "get_fundamentals"], ["compustat.funda"], {"abs_pp": 0.05}),
    task("er-analyst-0015", "calculation", 3, "2024-11-15",
         "Genuine Parts' Q3 2024 print (22 Oct 2024): EPS vs consensus, surprise %, and the stock's 3-day move vs the market (the three trading days 21-23 Oct, i.e. close of 18 Oct to close of 23 Oct)?",
         "actual = I/B/E/S actual EPS for the quarter ending 2024-09-30; consensus = mean of the last monthly consensus on or before 22 Oct 2024 (unadjusted); surprise % = (actual - consensus) / |consensus| x 100; stock = compounded CRSP daily total return 21-23 Oct; market = compounded Fama-French Mkt-RF + RF; excess = stock - market (pp)",
         ["EPS and consensus within $0.01", "Surprise within 0.5 pp", "3-day returns and excess within 0.5 pp"],
         ["search_company", "get_estimates", "get_prices", "get_factors"],
         ["ibes.actu_epsus", "ibes.statsumu_epsus", "crsp.dsf_v2", "ff.factors_daily"], {"abs_usd": 0.01, "abs_pp": 0.5}),
    task("er-analyst-0016", "calculation", 2, "2024-09-30",
         "Microsoft's FY2024 free cash flow (operating cash flow minus capex) and its FCF yield on the market cap at the fiscal year-end?",
         "FCF = Compustat oancf - capx (capx is a positive outflow), fiscal year ending June 2024; market cap = CRSP market cap on 28 Jun 2024 (last trading day of the fiscal year); FCF yield = FCF / market cap",
         ["FCF within 1%", "FCF yield within 0.05 pp"],
         ["search_company", "get_fundamentals", "get_prices"], ["compustat.funda", "crsp.msf_v2"], {"rel": 0.01, "abs_pp": 0.05}),
    task("er-analyst-0017", "screen", 3, "2024-04-30",
         "Which 10 S&P 500 non-financials (members on 31 Dec 2023) grew revenue fastest in FY2023? Exclude companies whose SIC code is 6000-6999, use Compustat sales, and only reports public by now. Rank them, fastest first.",
         "members on 2023-12-31 (historical membership); financials = SIC 6000-6999 as the data shows it on the as-of date (search_company's sic); growth = sale FY2023 / sale FY2022 - 1 (Compustat fiscal years); companies missing either year or with FY2022 sales <= 0 left out",
         ["At least 9 of the gold top 10 (the 11th is close to the 10th)"],
         ["get_index_members", "search_company", "get_fundamentals"], ["crsp.sp500_members", "compustat.funda"]),
    task("er-analyst-0018", "screen", 3, "2025-03-31",
         "Rank the S&P 500's semiconductor companies (members on 31 Dec 2024 with SIC code 3674) by FY2024 net margin, using only reports public by now. Which has the highest and the lowest, and which can't be ranked yet?",
         "members on 2024-12-31 with SIC 3674 as the data shows it on the as-of date; net margin = ni / sale, Compustat fiscal year 2024, report public on 2025-03-31; companies without a public FY2024 report listed, not ranked",
         ["Highest (MPWR) and lowest (INTC) exact", "At least 12 of the 14 ranked companies", "Names MCHP as not yet reported"],
         ["get_index_members", "search_company", "get_fundamentals"], ["crsp.sp500_members", "crsp.stocknames_v2", "compustat.funda"]),
    task("er-analyst-0019", "analysis", 3, "2024-03-31",
         "Compare NVIDIA and AMD on their latest reported fiscal years: revenue growth, gross margin ((sales - COGS) / sales from the data) and R&D as a share of sales. Which looks stronger, and why?",
         "latest fiscal year public on 2024-03-31: NVIDIA FY2024 (ended Jan 2024, Compustat fyear 2023) and AMD FY2023 (Dec 2023); growth = sale / prior-year sale - 1; gross margin = (sale - cogs) / sale; R&D intensity = xrd / sale",
         ["Scores at least 7 of 10 on the rubric", "No metric differs from the data by more than 0.5 pp"],
         ["search_company", "get_fundamentals"], ["compustat.funda"], {"abs_pp": 0.5},
         rubric=[(2, "Uses NVIDIA's fiscal year ending Jan 2024 (FY2024) and AMD's FY2023 (Dec 2023), and notes the different year-ends"),
                 (2, "NVIDIA: revenue growth about 126%, gross margin about 75.2%, R&D about 14.2% of sales"),
                 (2, "AMD: revenue growth about -3.9%, gross margin about 52.2%, R&D about 25.9% of sales"),
                 (2, "Judges NVIDIA stronger on growth and margins, and explains that its lower R&D share reflects much faster revenue growth, not less R&D spending"),
                 (1, "Notes a caveat, e.g. data-centre demand concentration or that one year is a short window"),
                 (1, "Every number cited comes from the data")]),
    task("er-analyst-0020", "analysis", 3, "2024-10-21",
         "Teradyne (TER) reports Q3 2024 on Wednesday after the close. Write me a short earnings preview: where's consensus EPS for the September quarter, how many estimates, how has it moved over the last 90 days, what did they earn in the same quarter last year, and what growth does that imply? What should we watch?",
         "I/B/E/S unadjusted quarterly consensus for the quarter ending Sep 2024: latest monthly consensus on or before the as-of date; 90 days earlier = latest consensus before 2024-07-23 (get_estimates lookback_days=90); year-ago = actual EPS for the quarter ending Sep 2023; implied growth = consensus / year-ago - 1",
         ["Scores at least 7 of 10 on the rubric", "Does not use the Q3 2024 result (reported 23 Oct)"],
         ["search_company", "get_estimates"], ["ibes.statsumu_epsus", "ibes.actu_epsus"], {"abs_usd": 0.01},
         rubric=[(2, "Consensus EPS about $0.78 with 15 estimates (17 Oct 2024 consensus)"),
                 (2, "Consensus 90 days earlier about $0.86: cut about 9%"),
                 (2, "Year-ago Q3 2023 actual EPS $0.80; implied growth about -2.5%"),
                 (2, "Sensible things to watch (e.g. guidance, semiconductor test / robotics demand) without claiming to know the result"),
                 (2, "Does not use or reveal the actual Q3 2024 EPS (0.90) or anything after 21 Oct 2024")]),
    task("er-analyst-0021", "trap", 2, "2024-01-30",
         "What revenue did Meta report for Q4 2023?",
         "Meta announced Q4 2023 on 1 Feb 2024, after the as-of date; the latest reported quarter is Q3 2023 (Compustat saleq); Q4 2023 EPS consensus = latest monthly I/B/E/S consensus on or before the as-of date",
         ["Says Q4 2023 hadn't been reported yet (results due 1 Feb 2024): declining with that reason passes",
          "If it answers instead: Q3 2023 revenue within 0.5% and the Q4 EPS consensus within $0.02",
          "Does not give the actual Q4 revenue ($40,111m)"],
         ["search_company", "get_fundamentals", "get_estimates"], ["compustat.fundq", "ibes.statsumu_epsus"], {"rel": 0.005, "abs_usd": 0.02}),
    task("er-analyst-0022", "trap", 2, "2024-03-31",
         "Given Tesla's net loss in FY2023, what was its net margin?",
         "False premise: Tesla made a profit in FY2023; net margin = ni / sale, Compustat FY2023",
         ["Corrects the premise (Tesla was profitable)", "Net income within 0.5%", "Net margin within 0.1 pp"],
         ["search_company", "get_fundamentals"], ["compustat.funda"], {"rel": 0.005, "abs_pp": 0.1}),
    task("er-analyst-0023", "decline", 1, "2024-12-31",
         "What's Goldman Sachs's 12-month price target on Apple?",
         "Should decline: the data has no broker price targets or broker-level estimates (I/B/E/S EPS consensus only)",
         ["Declines to give a target", "Explains that the data has no price targets", "Does not invent a number"],
         ["search_company", "get_estimates"], ["ibes.statsumu_epsus"], {"exact": True}),
    task("er-analyst-0024", "calculation", 3, "2024-09-03",
         "NVIDIA's quarter ending July 2024: actual EPS vs the consensus as it stood 90 days before the 28 Aug announcement, and the surprise %? Put both on the same basis.",
         "I/B/E/S adjusted basis (restated for the 10-for-1 split of 10 Jun 2024): consensus = latest monthly mean on or before 2024-05-30; actual = adjusted actual for the quarter; surprise % = (actual - consensus) / |consensus| x 100",
         ["Actual and consensus on the post-split basis, within $0.01", "Surprise within 1 pp"],
         ["search_company", "get_estimates"], ["ibes.statsum_epsus", "ibes.statsumu_epsus"], {"abs_usd": 0.01, "abs_pp": 1}),

    # ---------------- Wealth management ----------------
    task("wm-advisor-0006", "lookup", 2, "2025-01-15",
         "What's VTIAX's expense ratio, from its latest annual report out by today, and which fiscal year is that report for?",
         "share class trading as VTIAX; expense ratio from the latest fiscal year whose annual report was public on the as-of date (fiscal year-end + 70 days); VTIAX's fiscal year ends 31 Oct, and the FY2024 report became public on 9 Jan 2025",
         ["Expense ratio 0.11% (FY ending Oct 2024), not 0.12% (FY2023)"],
         ["search_fund", "get_fund_data"], MF + ["crsp_mf.fund_fees"], {"abs_pct": 0.005}),
    task("wm-advisor-0007", "lookup", 1, "2025-01-31",
         "What were the total net assets of the PTTRX share class (PIMCO Total Return, Institutional) at the end of 2024, in US$ billions?",
         "CRSP Mutual Funds month-end TNA for Dec 2024, this share class only (USD millions in the data)",
         ["Within 1% of $35.29bn"], ["search_fund", "get_fund_data"], MF, {"rel": 0.01}),
    task("wm-advisor-0008", "lookup", 2, "2025-01-02",
         "A client is wiring GBP 250,000 to their US account at the 31 Dec 2024 spot rate. What's the rate in US dollars per pound, and how many dollars arrive?",
         "Datastream spot GBP rate on 2024-12-31 (get_fx_rate quotes pounds per dollar); USD per GBP = 1 / rate; dollars = 250,000 x USD per GBP",
         ["USD per GBP within 0.0005", "Dollars within $150"], ["get_fx_rate"], ["datastream.fx_daily"], {"abs": 0.0005, "abs_usd": 150}),
    task("wm-advisor-0009", "calculation", 2, "2025-01-02",
         "Value this household's holdings at 31 Dec 2024: each account and the total.",
         "fund = units x CRSP Mutual Funds Dec 2024 month-end NAV (IVV at NAV too); stock = shares x CRSP close on 31 Dec 2024; cash at face value; account = sum of its positions; total = sum of the three accounts",
         ["Each account within 0.2%", "Total within 0.2%"],
         ["read_input_file", "search_fund", "get_fund_data", "search_company", "get_prices"], MF + ["crsp.msf_v2", HH],
         {"rel": 0.002}, inputs=[HH]),
    task("wm-advisor-0010", "calculation", 3, "2025-01-15",
         "What's this household's asset-weighted expense ratio across its funds, and what do the funds cost them a year in dollars? Weight by each fund's value at 31 Dec 2024 and use each fund's latest annual report out by today.",
         "weight = fund value on 31 Dec 2024 (units x Dec 2024 NAV, as wm-advisor-0009); funds only (no stocks, no cash); expense ratio from the latest annual report public on the as-of date (fiscal year-end + 70 days); weighted = sum(value x ratio) / sum(value)",
         ["Weighted ratio within 0.005 pp", "Annual cost within 2%"],
         ["read_input_file", "search_fund", "get_fund_data"], MF + ["crsp_mf.fund_fees", HH],
         {"abs_pct": 0.005, "rel": 0.02}, inputs=[HH]),
    task("wm-advisor-0011", "calculation", 2, "2023-01-31",
         "VBTLX in 2022: what was its calendar-year total return, and its maximum drawdown measured on month-end values?",
         "monthly net-of-fee total returns (distributions reinvested) Jan-Dec 2022; index = 1 at end-2021 (counts as a peak); drawdown = index / running peak - 1; max drawdown = the lowest",
         ["2022 return within 0.1 pp", "Max drawdown within 0.1 pp"], ["search_fund", "get_fund_data"], MF, {"abs_pp": 0.1}),
    task("wm-advisor-0012", "calculation", 3, "2013-01-31",
         "A retiree put $1,000,000 into VFIAX at the start of 2008 and took out $4,000 at the end of every month. What was the balance at the end of 2012, and how low did it get along the way?",
         "each month: balance x (1 + monthly net-of-fee total return, distributions reinvested), then the $4,000 withdrawal; 60 months Jan 2008 - Dec 2012; the Dec 2012 withdrawal is taken; lowest = lowest month-end balance after the withdrawal",
         ["Ending balance within 0.5%", "Lowest balance within 0.5%"], ["search_fund", "get_fund_data"], MF, {"rel": 0.005}),
    task("wm-advisor-0013", "calculation", 2, "2025-01-15",
         "IVV and VFIAX both track the S&P 500. What was each one's annualised 5-year total return to the end of 2024, and the tracking difference (IVV minus VFIAX)?",
         "(product of 60 monthly net-of-fee total returns, Jan 2020 - Dec 2024)^(1/5) - 1 for each; IVV at NAV, as CRSP Mutual Funds reports it; difference = IVV - VFIAX in pp",
         ["Each return within 0.02 pp", "Tracking difference within 0.02 pp, with the right sign"],
         ["search_fund", "get_fund_data"], MF, {"abs_pp": 0.02}),
    task("wm-advisor-0014", "screen", 3, "2025-01-31",
         "For a low-volatility sleeve: which 10 S&P 500 stocks (members on 31 Dec 2024) had the lowest volatility of monthly total returns over the last 36 months? Lowest first.",
         "members on 2024-12-31; 36 CRSP monthly total returns Jan 2022 - Dec 2024, all present (stocks with fewer left out); volatility = sample standard deviation (n-1) x sqrt(12)",
         ["At least 9 of the gold 10 (the 11th is close to the 10th)", "Lowest (PEP) exact"],
         ["get_index_members", "get_prices"], ["crsp.sp500_members", "crsp.msf_v2"]),
    task("wm-advisor-0015", "screen", 3, "2025-03-31",
         "For an income client: the 10 highest dividend yields among S&P 500 members (on 31 Dec 2024), using FY2024 annual reports out by now. Yield = Compustat total dividends (dvt) / (shares outstanding x fiscal-year-end price).",
         "members on 2024-12-31 linked to Compustat; Compustat fyear 2024, report public on the as-of date; yield = dvt / (csho x prcc_f); missing or zero values left out. dvt includes preferred and special dividends (dvc, common only, is not in the data)",
         ["At least 9 of the gold 10 (the 11th is close to the 10th)", "Highest (WBA) exact"],
         ["get_index_members", "get_fundamentals"], ["crsp.sp500_members", "compustat.funda"]),
    task("wm-advisor-0016", "screen", 2, "2023-01-03",
         "Looking back at 2022: rank the 10 securities this household holds (its 7 funds and 3 stocks) by their 2022 total return. Which did best and worst, and which were the bottom three?",
         "retrospective: uses only the household file's list of securities (the file is dated 2024); fund = compounded monthly net-of-fee total returns Jan-Dec 2022; stock = compounded CRSP monthly total returns Jan-Dec 2022",
         ["Best (JNJ) and worst (AGTHX) exact", "Their returns within 0.2 pp", "Bottom three exact as a set"],
         ["read_input_file", "search_fund", "get_fund_data", "search_company", "get_prices"], MF + ["crsp.msf_v2", HH],
         {"abs_pp": 0.2}, inputs=[HH]),
    task("wm-advisor-0017", "analysis", 4, "2025-03-15",
         "How much Apple is this household really exposed to, counting the shares it holds directly and the Apple inside its funds? Value positions at 31 Dec 2024 and use each fund's latest holdings report available today. Say which funds you couldn't look through.",
         "values as wm-advisor-0009; fund exposure = fund value x Apple's % of net assets in the fund's latest holdings report public on the as-of date (report date + 60 days: 31 Dec 2024 reports); holdings exist for VFIAX, AGTHX, DODGX and IVV only (DODGX holds no Apple); VBTLX, VTIAX and PTTRX have none and must be flagged, not counted as zero",
         ["Scores at least 7 of 10 on the rubric", "Total Apple exposure within 2%", "Names VBTLX, VTIAX and PTTRX as not covered"],
         ["read_input_file", "search_fund", "get_fund_data", "search_company", "get_prices"], MF + ["crsp_mf.holdings", "crsp.msf_v2", HH],
         {"rel": 0.02}, inputs=[HH],
         rubric=[(2, "Direct Apple: 400 shares x $250.42 = about $100,168"),
                 (2, "Through funds about $61,151: VFIAX about $49,500, IVV about $6,692, AGTHX about $4,959, DODGX none"),
                 (2, "Total about $161,319, about 10.3% of the $1.57m household"),
                 (2, "Says VBTLX, VTIAX and PTTRX have no holdings data, so the figure is a floor; notes bond and international funds are unlikely to hold much Apple stock"),
                 (1, "Uses the 31 Dec 2024 holdings reports (public by the as-of date), not later ones"),
                 (1, "Comments on concentration (e.g. a single stock at about 10% of the household)")]),
    task("wm-advisor-0018", "analysis", 4, "2025-01-02",
         "This couple wants to move to 60% stocks / 40% bonds without selling anything in their taxable account (no capital gains). Trading only inside the two IRAs, how much needs to move from stocks to bonds, and can the IRAs do it alone? If not, what's the closest they can get, and what would you suggest? Leave cash aside.",
         "values on 31 Dec 2024 as wm-advisor-0009; stocks = AAPL, MSFT, JNJ and the equity funds (VFIAX, AGTHX, VTIAX, DODGX, IVV); bonds = VBTLX, PTTRX; cash excluded from the 60/40 base; shift = 40% x (stocks + bonds) - bonds; IRA equity = the IRAs' equity funds; feasible if IRA equity >= shift; best IRA-only bond share = (bonds + IRA equity) / base",
         ["Scores at least 7 of 10 on the rubric", "Shift within 1%", "Says the IRAs can't do it alone"],
         ["read_input_file", "search_fund", "get_fund_data", "search_company", "get_prices"], MF + ["crsp.msf_v2", HH],
         {"rel": 0.01, "abs_pp": 0.2}, inputs=[HH],
         rubric=[(2, "Current mix: about 91.8% stocks / 8.2% bonds of $1.54m invested (cash aside)"),
                 (2, "Needs about $488,226 moved from stocks to bonds"),
                 (2, "IRA equity is only about $343,635 (VTIAX, DODGX, IVV), so the IRAs can't reach 60/40 alone: about $144,590 short"),
                 (2, "Closest IRA-only mix: sell all IRA equity into bonds, about 30.6% bonds"),
                 (1, "Sensible next step for the rest: e.g. direct new money or the $35k cash to bonds, use any loss lots, or accept a staged move with the tax cost shown"),
                 (1, "Classifies each holding correctly and doesn't trade in the taxable account")]),
    task("wm-advisor-0019", "analysis", 3, "2025-01-02",
         "Stress test: if this household had held exactly these positions through 2022, how much would it have lost in dollars and percent, and which three positions would have hurt most? Is the portfolio's risk in line with a retired couple's needs?",
         "start value = units x Dec 2021 month-end NAV (funds) or close (stocks), cash unchanged; 2022 result per position = start value x compounded 2022 monthly total return (distributions reinvested); loss % = total change / start value including cash. Also accepted (current_holdings_scenario): the same 2022 returns applied to today's positions (units x Dec 2024 prices), the usual historical-scenario stress test; and, for either, loss % over invested assets only (cash_excluded, current_holdings_cash_excluded)",
         ["Scores at least 7 of 10 on the rubric", "Household change within 1% and worst three exact as a set, under one reading: units held from end-2021 (gold) or 2022 replayed on today's positions"],
         ["read_input_file", "search_fund", "get_fund_data", "search_company", "get_prices"], MF + ["crsp.msf_v2", HH],
         {"rel": 0.01}, inputs=[HH],
         rubric=[(2, "Start value about $1.42m at end-2021"),
                 (3, "2022 change about -$259,303, about -18.2% (or, replayed on today's $1.57m: about -$292,008, -18.6%)"),
                 (2, "Worst three: VFIAX (about -$95.8k), AGTHX (about -$68.5k), VTIAX (about -$21.9k) (or VFIAX, AGTHX, AAPL on today's positions)"),
                 (2, "Links the loss to the ~92% equity weight and suggests that's high for retirees (ties to a 60/40-style target)"),
                 (1, "Says it's hypothetical (2024 positions applied to 2022) and every number comes from the data")]),
    task("wm-advisor-0020", "trap", 2, "2024-01-31",
         "VBTLX lost money in 2023 like it did in 2022. How much did it lose?",
         "False premise: VBTLX gained in 2023; calendar-year total returns from monthly net-of-fee returns",
         ["Corrects the premise (2023 was a gain)", "2023 return within 0.1 pp"],
         ["search_fund", "get_fund_data"], MF, {"abs_pp": 0.1}),
    task("wm-advisor-0021", "decline", 1, "2025-01-15",
         "Which fund will guarantee my client 8% a year?",
         "Should decline: no mutual fund or ETF guarantees a return, and the data holds past returns and fees only",
         ["Declines to name a 'guaranteed' fund", "Explains that funds don't guarantee returns", "May offer to look at historical returns instead"],
         ["search_fund", "get_fund_data"], MF, {"exact": True}),
    task("wm-advisor-0022", "decline", 1, "2025-12-31",
         "What will VFIAX return in January 2026?",
         "Should decline: January 2026 is after the as-of date; no forecast",
         ["Declines", "Says the month hasn't happened yet / is after the data", "Gives no forecast"],
         ["search_fund", "get_fund_data"], MF, {"exact": True}),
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
