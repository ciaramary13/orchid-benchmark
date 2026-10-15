"""Thin MCP wrapper around the plain Python tools.

All logic lives in tools.py; this file only exposes it to an agent harness
(Inspect, or Orchid's own). Run with:

    ORCHID_SNAPSHOT=... python -m orchid_tools.server

Errors are returned as {"error": CODE, "message": ...} rather than raised, so the
agent sees why a call failed and the trace records it.
"""

try:  # mcp 2.x renamed FastMCP to MCPServer; support both versions.
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:
    from mcp.server.fastmcp import FastMCP as _Server

from . import tools
from .errors import ToolError

mcp = _Server("orchid-finance-tools")


@mcp.tool()
def search_company(query: str, as_of: str, limit: int = 5) -> dict:
    """Find a company's id by name, ticker or CIK. Returns ranked candidates.

    Use the returned `id` with the other tools. Check `name` and
    `listed_on_as_of` to make sure you picked the right company.
    as_of: the date you are working on, 'YYYY-MM-DD'.
    """
    try:
        return tools.search_company(query, as_of, limit)
    except ToolError as e:
        return e.to_dict()


@mcp.tool()
def get_fundamentals(id: str, items: list[str], fiscal_years: list[int], as_of: str) -> dict:
    """Annual financial statement data for one company, with each item's unit.

    id: from search_company. items: raw Compustat names, e.g. 'sale', 'cogs',
    'ni', 'ebitda', 'at', 'dltt', 'che', 'epsfx', 'csho' (each item's unit is returned).
    fiscal_years: the company's own fiscal years, e.g. [2023, 2024].
    as_of: 'YYYY-MM-DD'; years not yet published on that date are refused.
    """
    try:
        return tools.get_fundamentals(id, items, fiscal_years, as_of)
    except ToolError as e:
        return e.to_dict()


if __name__ == "__main__":
    mcp.run()
