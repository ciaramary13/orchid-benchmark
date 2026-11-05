"""Thin MCP wrapper around the plain Python tools.

All logic lives in tools.py; this file only exposes it to an agent harness
(Inspect, or Orchid's own). Run with:

    ORCHID_SNAPSHOT=... python -m orchid_tools.server

Errors are returned as {"error": CODE, "message": ...} rather than raised, so the
agent sees why a call failed and the trace records it.
"""

import json

try:  # mcp 2.x renamed FastMCP to MCPServer; support both versions.
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:
    from mcp.server.fastmcp import FastMCP as _Server

from . import faults, funds, macro, markets, tools
from .errors import ToolError

mcp = _Server("orchid-finance-tools")


def _run(fn, *args, **kwargs) -> dict:
    try:
        return fn(*args, **kwargs)
    except ToolError as e:
        return e.to_dict()


def _listify(value):
    """A list sent as JSON text ('["126554", "001045"]') becomes a real list. Some models
    (GLM in the pilot) send lists this way; without this, a batch fails as one unknown id."""
    if isinstance(value, str) and value.strip().startswith("[") and value.strip().endswith("]"):
        try:
            parsed = json.loads(value)
        except ValueError:
            return value
        if isinstance(parsed, list):
            return parsed
    return value


def _call(fn, *args, **kwargs) -> dict:
    args = [_listify(a) for a in args]
    kwargs = {k: _listify(v) for k, v in kwargs.items()}
    # faults.apply is a no-op unless ORCHID_BREAK_TOOLS is set (broken-tool test).
    return faults.apply(fn.__name__, lambda: _run(fn, *args, **kwargs))


@mcp.tool()
def search_company(query: str, as_of: str, limit: int = 5) -> dict:
    """Find a company's id by name, ticker or CIK. Returns ranked candidates.

    Use the returned `id` with the other tools. Check `name` and
    `listed_on_as_of` to make sure you picked the right company.
    as_of: the date you are working on, 'YYYY-MM-DD'.
    """
    return _call(tools.search_company, query, as_of, limit)


@mcp.tool()
def get_fundamentals(id: str | list[str], items: list[str], fiscal_years: list[int], as_of: str,
                     period: str = "annual", fiscal_quarters: list[int] | None = None) -> dict:
    """Financial statement data for one company (or a list of up to 600 ids), with each item's unit.

    id: from search_company. items: raw Compustat names. Annual: 'sale', 'cogs',
    'ni', 'ebitda', 'at', 'dltt', 'dlc', 'che', 'epsfx', 'csho', ... Quarterly
    (period='quarterly'): the same names ending in q ('saleq', 'niq', 'epsfxq');
    cash-flow items end in y and are fiscal year to date ('oancfy', 'capxy').
    fiscal_years: the company's own fiscal years, e.g. [2023, 2024];
    fiscal_quarters: [1, 2, 3, 4] by default.
    as_of: 'YYYY-MM-DD'; periods not yet reported on that date are refused.
    A long list of ids may come back in parts: call again with `not_returned_ids`
    if it is present.
    """
    return _call(tools.get_fundamentals, id, items, fiscal_years, as_of, period, fiscal_quarters)


@mcp.tool()
def get_prices(id: str | list[str] | None = None, start_date: str | None = None, end_date: str | None = None,
               as_of: str | None = None, frequency: str = "monthly", fields: list[str] | None = None,
               permno: int | None = None) -> dict:
    """CRSP stock prices, returns, market cap and volume for one company (or a list of up to 600 ids).

    id: from search_company (or give a CRSP permno instead). frequency: 'monthly'
    or 'daily'. fields: price, total_return, price_return, market_cap, volume,
    shares_outstanding (default all). Returns are decimals; market cap is USD
    thousands; prices are not split-adjusted. A missing return means the stock
    did not trade, never 0%. Dates: 'YYYY-MM-DD'; nothing after as_of is returned.
    Without start_date you get the latest observation on or before end_date
    (default as_of). A long list of ids may come back in parts: call again with
    `not_returned_ids` if it is present.
    """
    return _call(markets.get_prices, id, start_date, end_date, as_of, frequency, fields, permno)


@mcp.tool()
def get_index_members(as_of: str, date: str | None = None, id: str | None = None) -> dict:
    """S&P 500 constituents on a date (default as_of), including companies later removed.

    Returned as a table: `columns` names the fields, and each entry of `members`
    is one row in that order (id, ticker, name, permno, date added).
    With id (from search_company): that company's membership history up to as_of
    and whether it was a member on `date`.
    """
    return _call(markets.get_index_members, as_of, date, id)


@mcp.tool()
def get_factors(start_date: str, end_date: str, as_of: str, frequency: str = "monthly") -> dict:
    """Fama-French factors Mkt-RF, SMB, HML, RF (+ Mom monthly), in PERCENT per period.

    frequency: 'monthly' (dated month-end) or 'daily'. RF is the 1-month T-bill return.
    """
    return _call(markets.get_factors, start_date, end_date, as_of, frequency)


@mcp.tool()
def get_estimates(id: str, as_of: str, period_type: str = "annual", fiscal_period_end: str | None = None,
                  lookback_days: int = 0, basis: str = "unadjusted") -> dict:
    """I/B/E/S analyst EPS consensus (mean, median, number of estimates, revisions) and reported EPS.

    id: from search_company. period_type: 'annual' or 'quarterly' (they can share
    a period end, e.g. a December fiscal year). Default: the latest monthly
    consensus on or before as_of; lookback_days returns each monthly consensus in
    that window. fiscal_period_end: 'YYYY-MM' to pick one period. basis:
    'unadjusted' (numbers as published then) or 'adjusted' (restated for later
    stock splits; use it to compare an estimate with an actual across a split).
    """
    return _call(markets.get_estimates, id, as_of, period_type, fiscal_period_end, lookback_days, basis)


@mcp.tool()
def get_yield_curve(start_date: str, end_date: str, as_of: str, maturities: list[str] | None = None) -> dict:
    """US Treasury constant-maturity yields from FRED, daily, in PERCENT.

    maturities: 1M, 3M, 6M, 1Y, 2Y, 3Y, 5Y, 7Y, 10Y, 20Y, 30Y (default all), or
    'TB3MS' for the monthly average 3-month T-bill rate. Holidays come back as None.
    """
    return _call(macro.get_yield_curve, start_date, end_date, as_of, maturities)


@mcp.tool()
def get_fx_rate(currency: str | list[str], start_date: str, end_date: str, as_of: str,
                rate_type: str = "spot") -> dict:
    """Daily FX mid rates vs the US dollar, always as units of `currency` per 1 USD.

    currency: ISO code, e.g. 'EUR', or a list like ['EUR', 'JPY', 'MXN'] to get
    many currencies in one call (results per currency; any without that rate
    type are listed under errors). rate_type: 'spot', '1m_forward' or '3m_forward'.
    """
    return _call(macro.get_fx_rate, currency, start_date, end_date, as_of, rate_type)


@mcp.tool()
def get_futures_prices(as_of: str, symbol: str | list[str] | None = None,
                       contract: str | list[str | dict] | None = None,
                       start_date: str | None = None, end_date: str | None = None) -> dict:
    """Commodity and government bond futures: series list, contract list, or daily settlements.

    No symbol: the 34 series with quote units and contract sizes. symbol (e.g.
    'CL', 'GC'): contracts trading in the window with last trade dates. symbol +
    contract ('2020-05', 'MAY2020'): daily settlement, volume, open interest.
    Lists save calls:
    - symbol=['CL', 'GC', ...] with no contract lists each series' contracts at once;
    - contract=['NCL0222', 'NGC0222', ...] (Datastream codes from a contract list; no
      symbol needed, series can be mixed) returns each contract's settlements as a
      table (columns once, one row per day);
    - a contract item can carry its own window: {"contract": "NCL0222",
      "start_date": "2021-12-31", "end_date": "2022-01-13"}.
    Prices are in each contract's quote unit (check `quote_unit`).
    """
    return _call(macro.get_futures_prices, as_of, symbol, contract, start_date, end_date)


@mcp.tool()
def search_fund(query: str, as_of: str, limit: int = 5) -> dict:
    """Find a mutual fund or ETF share class by ticker or name. Returns `fund_id` for get_fund_data."""
    return _call(funds.search_fund, query, as_of, limit)


@mcp.tool()
def get_fund_data(fund_id: int, start_date: str, end_date: str, as_of: str,
                  include: list[str] | None = None) -> dict:
    """Monthly return, NAV and assets (TNA), fees, style and top holdings for one fund share class.

    include: 'returns', 'fees', 'style', 'holdings' (default returns + fees).
    Returns are decimals net of fees; expense ratio is a decimal (0.0004 = 0.04%).
    """
    return _call(funds.get_fund_data, fund_id, start_date, end_date, as_of, include)


if __name__ == "__main__":
    mcp.run()
