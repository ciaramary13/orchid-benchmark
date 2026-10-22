"""The 11 mock tools as Inspect tools, with the task's as-of date enforced by the harness.

The tools take `as_of` from the agent. Here any as_of later than the task's is capped to the
task's date (and the result says so), so an agent can't see the future by passing a later
date. A missing as_of is filled with the task's date. Passing a wrong as_of still shows up
in the trace, for the tool-use grader.
"""

import functools
import inspect
from pathlib import Path

from inspect_ai.tool import ToolDef

from orchid_tools import server

REPO = Path(__file__).resolve().parents[1]

TOOLS = ["search_company", "get_fundamentals", "get_prices", "get_index_members", "get_factors",
         "get_estimates", "get_yield_curve", "get_fx_rate", "get_futures_prices", "search_fund",
         "get_fund_data"]

PARAMS = {
    "query": "Name, ticker or identifier to search for.",
    "as_of": "The date you are working on, 'YYYY-MM-DD'. Nothing published after it is returned.",
    "limit": "Maximum number of matches.",
    "id": "Company id from search_company (or a list of ids).",
    "items": "Raw Compustat item names, e.g. ['sale', 'cogs'].",
    "fiscal_years": "The company's own fiscal years, e.g. [2023, 2024].",
    "period": "'annual' or 'quarterly'.",
    "fiscal_quarters": "Fiscal quarters for period='quarterly' (default 1-4).",
    "start_date": "First date, 'YYYY-MM-DD'.",
    "end_date": "Last date, 'YYYY-MM-DD'.",
    "frequency": "'monthly' or 'daily'.",
    "fields": "Fields to return (default all).",
    "permno": "CRSP permno, instead of id.",
    "date": "Membership date, 'YYYY-MM-DD' (default as_of).",
    "period_type": "'annual' or 'quarterly'.",
    "fiscal_period_end": "'YYYY-MM' to pick one fiscal period.",
    "lookback_days": "Return each monthly consensus in this many days before as_of.",
    "basis": "'unadjusted' (as published) or 'adjusted' (restated for later splits).",
    "maturities": "Maturities such as '3M', '2Y', '10Y', or 'TB3MS'.",
    "currency": "ISO currency code, e.g. 'EUR'.",
    "rate_type": "'spot', '1m_forward' or '3m_forward'.",
    "symbol": "Futures series symbol, e.g. 'CL'.",
    "contract": "Contract month, e.g. '2020-05' or 'MAY2020'.",
    "fund_id": "fund_id from search_fund.",
    "include": "Any of 'returns', 'fees', 'style', 'holdings'.",
}


def _capped(fn, task_as_of):
    sig = inspect.signature(fn)

    @functools.wraps(fn)
    async def call(*args, **kwargs):
        bound = sig.bind(*args, **kwargs)
        asked = bound.arguments.get("as_of")
        note = None
        if not asked:
            bound.arguments["as_of"] = task_as_of
            note = f"as_of was missing; used the task date {task_as_of}"
        elif str(asked) > task_as_of:
            bound.arguments["as_of"] = task_as_of
            note = f"as_of {asked} is after today ({task_as_of}); capped to {task_as_of}"
        result = fn(*bound.args, **bound.kwargs)
        if note and isinstance(result, dict):
            result = {"harness_note": note, **result}
        return result

    return call


def task_tools(task_as_of, input_files=()):
    """Inspect tools for one task: the 11 data tools, plus read_input_file if it has inputs."""
    defs = []
    for name in TOOLS:
        fn = getattr(server, name)
        params = {p: PARAMS[p] for p in inspect.signature(fn).parameters}
        defs.append(ToolDef(_capped(fn, task_as_of), name=name,
                            description=inspect.getdoc(fn), parameters=params))
    if input_files:
        allowed = {Path(p).name: REPO / p for p in input_files}

        async def read_input_file(filename: str) -> str:
            path = allowed.get(Path(filename).name)
            if path is None:
                return f"Unknown file. Available: {sorted(allowed)}"
            return path.read_text(encoding="utf-8")

        defs.append(ToolDef(read_input_file, name="read_input_file",
                            description="Read a file attached to the question (CSV text).",
                            parameters={"filename": f"One of: {sorted(allowed)}"}))
    return [d.as_tool() for d in defs]
