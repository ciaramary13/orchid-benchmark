"""Documented errors every tool can raise.

Each error carries a short machine-readable code plus a plain-English message,
so the agent (and the trace) can tell *why* a call failed, not just that it did.
"""


class ToolError(Exception):
    code = "TOOL_ERROR"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message

    def to_dict(self) -> dict:
        return {"error": self.code, "message": self.message}


class BadInputError(ToolError):
    """An argument is malformed (bad date, empty query, wrong type)."""
    code = "BAD_INPUT"


class UnknownIdError(ToolError):
    """The company id does not exist in the snapshot."""
    code = "UNKNOWN_ID"


class UnknownItemError(ToolError):
    """A requested data item (column) is not offered by this tool."""
    code = "UNKNOWN_ITEM"


class NotYetPublishedError(ToolError):
    """The data exists, but was not public on the as_of date (look-ahead guard)."""
    code = "NOT_YET_PUBLISHED"


class NoDataError(ToolError):
    """Nothing in the snapshot matches the request."""
    code = "NO_DATA"
