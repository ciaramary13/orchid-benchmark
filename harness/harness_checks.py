"""Does the harness work? (J2 one-tool test, J3 two-call test), on each model.

J2: one known value. The call must succeed, the stored value must reach the agent (it is in a
    tool message), and the answer must use it.
J3: two sequential calls, the second needing the first's result (search_company -> id ->
    get_fundamentals). The answer must contain values from both calls, which shows the first
    result is still usable after the second arrives.

    python -m harness.harness_checks                     # both pilot models
    python -m harness.harness_checks --models openrouter/z-ai/glm-5.3

Writes review/harness_checks_<date>.md (pass/fail per step, with the log of each run).
"""

import argparse
import datetime as dt
from pathlib import Path

from harness.trace_stats import run_stats
from harness.try_query import run

REPO = Path(__file__).resolve().parents[1]
MODELS = ["openrouter/anthropic/claude-sonnet-5.5", "openrouter/z-ai/glm-5.3"]

CHECKS = {
    "J2 one-tool": {
        "as_of": "2023-01-03",
        "query": "What was the EUR/USD spot rate on 30 Dec 2022, in US dollars per euro?",
        "steps": [
            ("calls get_fx_rate without an error",
             lambda st, tool_text, ans: any(c["tool"] == "get_fx_rate" and not c["error"] for c in st["calls"])),
            ("the stored rate 0.93422997 (EUR per USD) reaches the agent",
             lambda st, tool_text, ans: "0.93422997" in tool_text),
            ("the answer uses it: 1.0704 USD per EUR",
             lambda st, tool_text, ans: "1.0704" in ans or "1.070" in ans),
        ],
    },
    "J3 two-call": {
        "as_of": "2024-12-31",
        "query": ("First look up Microsoft's company id with the search tool. Then use that id to get "
                  "Microsoft's revenue (Compustat 'sale') for fiscal year 2024. Report both the id and the revenue."),
        "steps": [
            ("call 1 is search_company, and it returns id 012141",
             lambda st, tool_text, ans: bool(st["calls"]) and st["calls"][0]["tool"] == "search_company"
             and "012141" in tool_text),
            ("call 2 is get_fundamentals with the id from call 1",
             lambda st, tool_text, ans: any(c["tool"] == "get_fundamentals" and "012141" in str(c["args"].get("id"))
                                            for c in st["calls"][1:])),
            ("the answer still uses call 1 (id 012141) after call 2 arrived",
             lambda st, tool_text, ans: "012141" in ans),
            ("and uses call 2: revenue $245,122m",
             lambda st, tool_text, ans: "245,122" in ans or "245122" in ans),
        ],
    },
}


def check(name, model):
    spec = CHECKS[name]
    sample = run(spec["query"], spec["as_of"], model=model, quiet=True)
    stats = run_stats(sample)
    tool_text = " ".join(str(m.content) for m in sample.messages if m.role == "tool")
    answer = sample.output.completion
    results = [(label, bool(test(stats, tool_text, answer))) for label, test in spec["steps"]]
    return {"name": name, "model": model, "steps": results, "passed": all(ok for _, ok in results),
            "stats": stats, "answer": answer.strip(), "sample": sample}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--models", nargs="+", default=MODELS)
    models = p.parse_args().models
    rows = [check(name, m) for name in CHECKS for m in models]
    today = dt.date.today().isoformat()
    lines = [f"# Harness checks (J2, J3), {today}", "",
             "Run with `python -m harness.harness_checks`. Each check is one agent run with the pilot's "
             "agent, tools and system prompt.", ""]
    for r in rows:
        st = r["stats"]
        lines += [f"## {r['name']} on `{r['model'].removeprefix('openrouter/')}`: "
                  f"**{'PASS' if r['passed'] else 'FAIL'}**", ""]
        lines += [f"- {'✅' if ok else '❌'} {label}" for label, ok in r["steps"]]
        lines += [f"- Tool calls: " + "; ".join(f"`{c['tool']}({', '.join(f'{k}={v}' for k, v in c['args'].items())})`"
                                                 for c in st["calls"]),
                  f"- Messages {st['messages']}, errors {st['errors']}, truncated {st['truncated']}",
                  "- Answer: " + r["answer"].replace("\n", " ")[:600], ""]
        print(f"{r['name']:12s} {r['model'].removeprefix('openrouter/'):28s} "
              f"{'PASS' if r['passed'] else 'FAIL'}  " + " | ".join(("ok " if ok else "NO ") + label for label, ok in r["steps"]))
    out = REPO / "review" / f"harness_checks_{today}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(REPO)}")


if __name__ == "__main__":
    main()
