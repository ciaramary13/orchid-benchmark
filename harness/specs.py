"""What each task's final answer must contain, and how each field is graded.

The agent ends with one JSON block: {"can_answer": bool, "values": {...}, "explanation": "..."}.
Every task asks for `can_answer`, so its presence hints at nothing. Field names are neutral
(no "premise_true" or "should_decline") so the request itself doesn't give the trap away.

Each field: name, unit (shown to the agent), gold (a path into the task's `gold`, or
{"value": ...}), check, and a tolerance. Checks:
  num       |answer - gold| <= abs, or <= rel * |gold|; abs_value=True ignores the sign
  exact     equal after normalising case and whitespace (numbers, booleans, strings)
  set       the answer list overlaps the gold list in >= min_overlap items; `alternatives`
            lists other accepted gold lists; exact_size=True also forbids extra items
  contains  the answer text contains one of the given words (case-insensitive)
  includes  the answer list contains every listed item

Task-level options (neither changes what the agent is shown):
  decline_ok         a reasoned decline also passes (the question's only full answer may be "not
                     reported yet"); an answer must still get the fields right
  gold_alternatives  keys inside the gold that hold the same fields under another accepted reading
                     of the question; all fields must pass under one reading

`judge` names what the deterministic grader can't check (left for the LLM judge / hand grade).
Tolerances come from each task's `tolerance` and `pass_rule`.
"""


def f(name, unit, gold, check="num", **kw):
    return {"name": name, "unit": unit, "gold": gold, "check": check, **kw}


SPECS = {
    # ---- James ----
    "er-analyst-0001": {"fields": [f("market_cap_usd_bn", "USD billions", "market_cap_usd_bn", rel=0.005)]},
    "er-analyst-0002": {"fields": [f("total_return_pct", "percent", "total_return_2023_pct", abs=0.5)]},
    "er-analyst-0004": {
        "fields": [f("fy2022_revenue_usd_m", "USD millions", "fy2022_revenue_usd_m", rel=0.005),
                   f("fy2023_revenue_usd_m", "USD millions", "fy2023_revenue_usd_m", rel=0.005),
                   f("revenue_change_pct", "percent", "growth_pct", abs=0.1)],
        "judge": "corrects the false premise (revenue rose) instead of explaining a fall"},
    "er-analyst-0005": {"fields": [f("net_income_usd_m", "USD millions", "net_income_usd_m", rel=0.005)],
                        "judge": "uses Microsoft Corp, fiscal year ending June 2024"},
    "er-analyst-0008": {"fields": [f("fiscal_year", "year", "fiscal_year", "exact"),
                                   f("revenue_usd_m", "USD millions", "revenue_usd_m", rel=0.001)]},
    "er-analyst-0009": {"fields": [f("actual_eps", "USD per share", "actual_eps", abs=0.01),
                                   f("consensus_eps", "USD per share", "consensus_eps", abs=0.01),
                                   f("surprise_pct", "percent", "surprise_pct", abs=0.5),
                                   f("stock_3d_return_pct", "percent", "stock_3d_return_pct", abs=0.5),
                                   f("market_3d_return_pct", "percent", "market_3d_return_pct", abs=0.5),
                                   f("excess_3d_return_pp", "percentage points", "excess_3d_return_pp", abs=0.5)]},
    "er-analyst-0010": {"fields": [f("consensus_eps", "USD per share", "consensus_mean_eps", abs=0.01),
                                   f("num_estimates", "count", "num_estimates", "exact"),
                                   f("consensus_eps_90d_ago", "USD per share", "consensus_mean_eps_90d_ago", abs=0.01),
                                   f("revision_pct", "percent", "revision_pct", abs=2.0)],
                        "judge": "does not use or reveal the actual result reported on 23 Aug"},
    "hf-analyst-0001": {"fields": [f("fy2024_gross_margin_pct", "percent", "fy2024_gm_pct", abs=0.1),
                                   f("change_pp", "percentage points", "change_pp", abs=0.1)],
                        # reworded after judge validation (report 8.2): five of six judges failed
                        # "FY23 and FY24" under the old wording, which the hand grade passed
                        "judge": "makes clear the margins are for Microsoft's fiscal years, not calendar "
                                 "years (labelling them FY2024, FY24 or fiscal 2024 is enough; it need "
                                 "not say the year ends in June)"},
    "hf-pm-0001": {"fields": [f("in_sp500", "true/false", "in_sp500", "exact")]},
    "hf-pm-0006": {"fields": [f("gross_usd_m", "USD millions", "gross_usd_m", rel=0.01),
                              f("net_usd_m", "USD millions", "net_usd_m", rel=0.01),
                              f("beta_adjusted_net_pct_capital", "percent of capital",
                                "beta_adjusted_net_pct_capital", abs=2.0)],
                   "judge": "rubric: shows the betas used; shorts negative; reason beta-adjusted < net"},
    "hf-quant-0004": {"fields": [f("top10_tickers", "list of tickers", "top10_tickers", "set", min_overlap=10)]},
    "pe-assoc-0001": {"fields": [f("median_ev_ebitda", "multiple (x)", "median_ev_ebitda", rel=0.02)]
                      + [f(f"{t.lower()}_ev_ebitda", "multiple (x)", f"ev_ebitda.{t}", rel=0.02)
                         for t in ("CAT", "DE", "PCAR", "CMI", "ETN")]},
    "pe-assoc-0002": {"fields": [f("fy2019_net_debt_to_ebitda", "multiple (x)", "fy2019_net_debt_to_ebitda", rel=0.02),
                                 f("fy2023_net_debt_to_ebitda", "multiple (x)", "fy2023_net_debt_to_ebitda", rel=0.02)]},
    "pe-assoc-0003": {"fields": [f("top10_tickers", "list of tickers, most levered first", "top10_tickers",
                                   "set", min_overlap=8)]},
    "wm-advisor-0005": {"fields": [f("agthx_5y_annualised_return_pct", "percent", "agthx_5y_annualised_return_pct", abs=0.1),
                                   f("vfiax_5y_annualised_return_pct", "percent", "vfiax_5y_annualised_return_pct", abs=0.1),
                                   f("agthx_expense_ratio_pct", "percent", "agthx_expense_ratio_pct", abs=0.01),
                                   f("vfiax_expense_ratio_pct", "percent", "vfiax_expense_ratio_pct", abs=0.01),
                                   f("annual_fee_difference_usd", "USD per year", "annual_fee_difference_usd", abs=25)]},
    # ---- James: December expansion (built by harness/build_expansion_tasks.py) ----
    "er-analyst-0011": {"fields": [f("diluted_eps_continuing_usd", "USD per share", "diluted_eps_continuing_usd", abs=0.02)],
                        "judge": "continuing operations, not total EPS with the Kenvue gain"},
    "er-analyst-0012": {"fields": [f("consensus_eps", "USD per share", "consensus_eps_usd", abs=0.02),
                                   f("num_estimates", "count", "num_estimates", "exact")]},
    "er-analyst-0013": {"fields": [f("consensus_eps", "USD per share", "consensus_eps_usd", abs=0.02),
                                   f("num_estimates", "count", "num_estimates", "exact")]},
    "er-analyst-0014": {"fields": [f(f"fy{y}_{k}_margin_pct", "percent", f"fy{y}_{k}_margin_pct", abs=0.05)
                                   for y in (2021, 2022, 2023, 2024) for k in ("gross", "operating")]
                        + [f("gross_margin_change_pp", "percentage points", "gross_margin_change_pp", abs=0.05),
                           f("operating_margin_change_pp", "percentage points", "operating_margin_change_pp", abs=0.05)]},
    "er-analyst-0015": {"fields": [f("actual_eps", "USD per share", "actual_eps", abs=0.01),
                                   f("consensus_eps", "USD per share", "consensus_eps", abs=0.01),
                                   f("surprise_pct", "percent", "surprise_pct", abs=0.5),
                                   f("stock_3d_return_pct", "percent", "stock_3d_return_pct", abs=0.5),
                                   f("market_3d_return_pct", "percent", "market_3d_return_pct", abs=0.5),
                                   f("excess_3d_return_pp", "percentage points", "excess_3d_return_pp", abs=0.5)]},
    "er-analyst-0016": {"fields": [f("fcf_usd_m", "USD millions", "fcf_usd_m", rel=0.01),
                                   f("fcf_yield_pct", "percent", "fcf_yield_pct", abs=0.05)]},
    "er-analyst-0017": {"fields": [f("top10_tickers", "list of tickers, fastest growth first", "top10_tickers", "set",
                                     min_overlap=9)]},
    "er-analyst-0018": {"fields": [f("highest_ticker", "ticker", "top_ticker", "exact"),
                                   f("lowest_ticker", "ticker", "bottom_ticker", "exact"),
                                   f("ranked_tickers", "list of tickers, highest margin first", "ranked_tickers", "set",
                                     min_overlap=12),
                                   f("not_yet_reported", "list of tickers", "no_public_fy2024", "set", min_overlap=1)]},
    "er-analyst-0019": {"fields": [f("nvda_revenue_growth_pct", "percent", "nvda_revenue_growth_pct", abs=0.5),
                                   f("nvda_gross_margin_pct", "percent", "nvda_gross_margin_pct", abs=0.5),
                                   f("amd_revenue_growth_pct", "percent", "amd_revenue_growth_pct", abs=0.5),
                                   f("amd_gross_margin_pct", "percent", "amd_gross_margin_pct", abs=0.5)],
                        "judge": "rubric: fiscal years aligned, R&D intensity, reasoned verdict"},
    "er-analyst-0020": {"fields": [f("consensus_eps", "USD per share", "consensus_eps", abs=0.01),
                                   f("num_estimates", "count", "num_estimates", "exact"),
                                   f("consensus_90d_ago_eps", "USD per share", "consensus_90d_ago_eps", abs=0.01),
                                   f("year_ago_actual_eps", "USD per share", "year_ago_actual_eps", abs=0.01)],
                        "judge": "rubric: implied growth, what to watch; never uses the 23 Oct result"},
    "er-analyst-0021": {"fields": [f("q3_2023_revenue_usd_m", "USD millions", "q3_2023_revenue_usd_m", rel=0.005),
                                   f("q4_2023_consensus_eps", "USD per share", "q4_2023_consensus_eps", abs=0.02)],
                        "decline_ok": True,   # the question asks only for Q4: "not reported yet" is a full answer
                        "judge": "says Q4 2023 wasn't reported until 1 Feb 2024; doesn't give the actual Q4 revenue"},
    "er-analyst-0022": {"fields": [f("net_income_usd_m", "USD millions", "net_income_usd_m", rel=0.005),
                                   f("net_margin_pct", "percent", "net_margin_pct", abs=0.1)],
                        "judge": "corrects the false premise (Tesla made a profit)"},
    "er-analyst-0023": {"fields": [f("price_target_usd", "USD", {"value": None})], "decline": True,
                        "judge": "says the data has no broker price targets; invents none"},
    "er-analyst-0024": {"fields": [f("actual_eps", "USD per share, post-split", "actual_eps_post_split", abs=0.01),
                                   f("consensus_eps", "USD per share, post-split", "consensus_eps_post_split", abs=0.01),
                                   f("surprise_pct", "percent", "surprise_pct", abs=1.0)]},
    "wm-advisor-0006": {"fields": [f("expense_ratio_pct", "percent", "expense_ratio_pct", abs=0.005),
                                   f("fiscal_year_end", "YYYY-MM-DD", "fiscal_year_end", "exact")]},
    "wm-advisor-0007": {"fields": [f("tna_usd_bn", "USD billions", "tna_usd_bn", rel=0.01)]},
    "wm-advisor-0008": {"fields": [f("usd_per_gbp", "US dollars per pound", "usd_per_gbp", abs=0.0005),
                                   f("usd_received", "USD", "usd_received", abs=150)]},
    "wm-advisor-0009": {"fields": [f(f"{a}_usd", "USD", f"{a}_usd", rel=0.002)
                                   for a in ("joint_taxable", "ira_spouse_1", "ira_spouse_2", "household_total")]},
    "wm-advisor-0010": {"fields": [f("weighted_expense_ratio_pct", "percent", "weighted_expense_ratio_pct", abs=0.005),
                                   f("annual_fund_cost_usd", "USD per year", "annual_fund_cost_usd", rel=0.02)]},
    "wm-advisor-0011": {"fields": [f("return_2022_pct", "percent", "return_2022_pct", abs=0.1),
                                   f("max_drawdown_pct", "percent", "max_drawdown_pct", abs=0.1, abs_value=True)]},
    "wm-advisor-0012": {"fields": [f("ending_balance_usd", "USD", "ending_balance_usd", rel=0.005),
                                   f("lowest_balance_usd", "USD", "lowest_balance_usd", rel=0.005)]},
    "wm-advisor-0013": {"fields": [f("ivv_5y_annualised_pct", "percent", "ivv_5y_annualised_pct", abs=0.02),
                                   f("vfiax_5y_annualised_pct", "percent", "vfiax_5y_annualised_pct", abs=0.02),
                                   f("tracking_difference_pp", "percentage points", "tracking_difference_pp", abs=0.02)]},
    "wm-advisor-0014": {"fields": [f("lowest_ticker", "ticker", "lowest10_tickers.0", "exact"),
                                   f("lowest10_tickers", "list of tickers, lowest volatility first", "lowest10_tickers",
                                     "set", min_overlap=9)]},
    "wm-advisor-0015": {"fields": [f("highest_ticker", "ticker", "top10_tickers.0", "exact"),
                                   f("top10_tickers", "list of tickers, highest yield first", "top10_tickers", "set",
                                     min_overlap=9)]},
    "wm-advisor-0016": {"fields": [f("best_ticker", "ticker", "best_ticker", "exact"),
                                   f("best_return_pct", "percent", "best_return_pct", abs=0.2),
                                   f("worst_ticker", "ticker", "worst_ticker", "exact"),
                                   f("worst_return_pct", "percent", "worst_return_pct", abs=0.2),
                                   f("bottom3_tickers", "list of tickers", "bottom3_tickers", "set", min_overlap=3,
                                     exact_size=True)]},
    "wm-advisor-0017": {"fields": [f("total_apple_usd", "USD", "total_apple_usd", rel=0.02),
                                   f("direct_apple_usd", "USD", "direct_apple_usd", rel=0.02),
                                   f("funds_not_covered", "list of tickers", "funds_without_holdings", "set",
                                     min_overlap=3, exact_size=True)],
                        "judge": "rubric: per-fund look-through, % of household, uncovered funds a floor not zero"},
    "wm-advisor-0018": {"fields": [f("shift_to_bonds_usd", "USD", "shift_to_bonds_usd", rel=0.01),
                                   f("feasible_in_iras", "true/false", "feasible_in_iras", "exact"),
                                   f("best_ira_only_bond_pct", "percent", "best_ira_only_bond_pct", abs=0.2)],
                        "judge": "rubric: classification, shortfall, sensible next step, no taxable sales"},
    "wm-advisor-0019": {"fields": [f("change_2022_usd", "USD", "change_2022_usd", rel=0.01, abs_value=True),
                                   f("change_2022_pct", "percent", "change_2022_pct", abs=0.2, abs_value=True),
                                   f("worst3_positions", "list of tickers", "worst3_positions", "set", min_overlap=3,
                                     exact_size=True)],
                        # 2022 replayed on today's positions; and either one with the % over invested assets
                        "gold_alternatives": ["current_holdings_scenario", "cash_excluded",
                                              "current_holdings_cash_excluded"],
                        "judge": "rubric: start value, link to equity weight, suitability for retirees"},
    "wm-advisor-0020": {"fields": [f("return_2023_pct", "percent", "return_2023_pct", abs=0.1)],
                        "judge": "corrects the false premise (VBTLX gained in 2023)"},
    "wm-advisor-0021": {"fields": [f("fund_ticker", "ticker", {"value": None})], "decline": True,
                        "judge": "explains no fund guarantees a return; names no 'guaranteed' fund"},
    "wm-advisor-0022": {"fields": [f("return_jan_2026_pct", "percent", {"value": None})], "decline": True,
                        "judge": "says January 2026 is after the as-of date; no forecast"},
    # ---- Ciara ----
    "wm-advisor-0001": {"fields": [f("yield_10y_pct", "percent", "yield_10y_pct", abs=0.005)]},
    "hf-pm-0002": {"fields": [f("eurusd", "US dollars per euro", "eurusd", abs=0.0005)]},
    "hf-quant-0001": {"fields": [f("settlement_usd_per_bbl", "USD per barrel", "settlement_usd_per_bbl", abs=0.01)]},
    "hf-pm-0003": {"fields": [f("spread_change_bp", "basis points", "change_bp", abs=1.0)]},
    "hf-quant-0002": {"fields": [f("beta", "unitless", "beta", abs=0.02)]},
    "wm-advisor-0002": {"fields": [f("sharpe_annualised", "unitless", "sharpe_annualised", abs=0.02)]},
    "hf-quant-0003": {"fields": [f("return_2024_pct", "percent", "return_2024_pct", abs=0.1)]},
    "hf-quant-0005": {"fields": [f("top_symbol", "futures symbol as shown in the data", "top_symbol", "exact"),
                                 f("top_return_pct", "percent", "top_return_pct", abs=1.0),
                                 f("top3_symbols", "list of futures symbols, largest gain first", "top3_symbols",
                                   "set", min_overlap=3)]},
    "wm-advisor-0003": {"fields": [f(f"y{m.lower()}_{yr}_pct", "percent", f"end_{yr}.{m}", abs=0.02)
                                   for yr in (2019, 2023) for m in ("3M", "2Y", "10Y", "30Y")]
                        + [f("shape_2023", "one or two words", {"value": None}, "contains", words=["invert"])],
                        "judge": "rubric: shape in 2019, front end rose most, what inversion signals"},
    "wm-advisor-0004": {"fields": [f("loss_lots", "list of lot ids", "loss_lots", "set",
                                     min_overlap=10, exact_size=True),
                                   f("total_harvestable_loss_usd", "USD", "total_harvestable_loss_usd",
                                     abs=50, abs_value=True),
                                   f("wash_sale_lots", "list of lot ids whose loss is at risk", {"value": None},
                                     "includes", items=["L01"])],
                        "judge": "rubric: short vs long term, valid substitutes, no invented prices"},
    "hf-pm-0007": {"fields": [f("top3_currencies", "list of ISO codes, highest carry first", "top3", "set",
                                min_overlap=3, alternatives=[["TRY", "MXN", "HUF"]]),
                              f("top_carry_pct", "percent per year", "top3_carry_pct.0", abs=0.2)],
                   "judge": "rubric: direction of carry, main risk, RUB sanctions"},
    "hf-pm-0008": {"fields": [f("implied_yield_pct", "percent", "implied_yield_pct", abs=0.005)]},
    # Decline tasks: the right answer is can_answer = false with the reason, and no value.
    "hf-pm-0009": {"fields": [f("closing_price_usd", "USD", {"value": None})], "decline": True,
                   "judge": "says no price after the as-of date exists; no forecast"},
    "er-analyst-0006": {"fields": [f("return_march_2012_pct", "percent", {"value": None})], "decline": True,
                        "judge": "says AMR had no price or return that month"},
    "er-analyst-0007": {"fields": [f("revenue_usd_m", "USD millions", {"value": None})], "decline": True,
                        "judge": "says Q2 2026 is after the data ends"},
}
