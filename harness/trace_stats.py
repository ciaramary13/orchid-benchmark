"""What happened inside one run, read back from its Inspect log.

Works on any log, including the pilot's (which predate the in-run tool log): every tool call
with its arguments, result size, error and whether Inspect truncated what the agent saw, plus
message count, repeated identical calls and why the run stopped.
"""

import json
from collections import Counter

from inspect_ai.event import ToolEvent


def _key(function, arguments):
    return function + json.dumps(arguments, sort_keys=True, default=str)


def run_stats(sample):
    """A dict describing one sample (one task run)."""
    calls = []
    for e in sample.events:
        if not isinstance(e, ToolEvent):
            continue
        text = e.result if isinstance(e.result, str) else json.dumps(e.result, default=str)
        error = e.error.message if e.error else None
        if error is None and ('"error"' in text[:200] or "'error'" in text[:200]):
            error = text[:160]   # a documented tool error (e.g. BAD_INPUT) returned as data
        calls.append({
            "tool": e.function,
            "args": e.arguments,
            "result_bytes": e.truncated[0] if e.truncated else len(text.encode("utf-8")),
            "truncated_to": e.truncated[1] if e.truncated else None,
            "error": error,
            "key": _key(e.function, e.arguments),
        })
    repeats = Counter(c["key"] for c in calls)
    data_calls = [c for c in calls if c["tool"] != "submit"]
    return {
        "messages": len(sample.messages),
        "tool_calls": len(data_calls),
        "distinct_calls": len({c["key"] for c in data_calls}),
        "repeated_calls": sum(n - 1 for k, n in repeats.items() if n > 1 and not k.startswith("submit")),
        "errors": sum(1 for c in data_calls if c["error"]),
        "truncated": sum(1 for c in data_calls if c["truncated_to"]),
        "submitted": any(c["tool"] == "submit" for c in calls),
        "stopped_by": sample.limit.reason if sample.limit else None,
        "calls": data_calls,
    }


def print_run(sample, width=300):
    """Print every tool call and result of one run, then a one-line summary."""
    stats = run_stats(sample)
    events = [e for e in sample.events if isinstance(e, ToolEvent)]
    for i, e in enumerate(events, 1):
        text = e.result if isinstance(e.result, str) else json.dumps(e.result, default=str)
        flag = f"  [TRUNCATED: {e.truncated[0]:,} bytes, agent saw {e.truncated[1]:,}]" if e.truncated else ""
        print(f"\n[{i}] {e.function}({json.dumps(e.arguments, default=str)}){flag}")
        print("    -> " + text[:width].replace("\n", " ") + (" ..." if len(text) > width else ""))
    print(f"\nmessages {stats['messages']} | tool calls {stats['tool_calls']} "
          f"({stats['distinct_calls']} distinct, {stats['repeated_calls']} repeated) | "
          f"errors {stats['errors']} | truncated {stats['truncated']} | "
          f"submitted {stats['submitted']} | stopped by: {stats['stopped_by'] or 'agent finished'}")
    return stats
