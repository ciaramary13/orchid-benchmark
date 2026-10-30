"""Why did runs hit the message limit? (J5)

For every run in a log folder that was stopped by the message limit, measure the four causes
Andrea asked about and name the main one:
  - lost or invisible results: Inspect truncated a tool result (it shows the agent only the
    first 16 KB by default), so the agent never saw part of the data;
  - tool errors and retries: many calls returned an error;
  - repeated identical calls: the same call, same arguments, more than once;
  - too many calls needed: every call distinct and succeeding, but the task needs more of them
    than the limit allows (one item per call);
  - wandering with no stop: none of the above.

    python -m harness.classify_capped logs/pilot
"""

import sys

from inspect_ai.log import list_eval_logs, read_eval_log

from harness.trace_stats import run_stats


def causes(st):
    found = []
    if st["truncated"]:
        found.append("lost or invisible results (truncated)")
    if st["errors"] >= 10:
        found.append("tool errors and retries")
    if st["repeated_calls"] >= 10:
        found.append("repeated identical calls")
    if st["distinct_calls"] >= 40 and st["repeated_calls"] == 0 and st["errors"] <= 10:
        found.append("too many calls needed (one item per call)")
    return found or ["wandering with no stop"]


def classify(log_dir):
    rows = []
    for info in sorted(list_eval_logs(log_dir), key=lambda i: i.name):
        log = read_eval_log(info.name)
        for s in sorted(log.samples or [], key=lambda s: s.id):
            if not s.limit or s.limit.type != "message":
                continue
            st = run_stats(s)
            truncated = [f"{c['tool']} {c['result_bytes']:,}→{c['truncated_to']:,} B"
                         for c in st["calls"] if c["truncated_to"]]
            rows.append({"task": s.id, "model": log.eval.model.split("/")[-1],
                         "messages": int(s.limit.limit), "attempted": s.limit.reason, **st,
                         "causes": causes(st), "truncated_detail": truncated})
    return rows


def main(log_dir="logs/pilot"):
    rows = classify(log_dir)
    print(f"{'task':16s} {'model':18s} calls distinct repeated errors truncated  cause(s)")
    for r in rows:
        print(f"{r['task']:16s} {r['model']:18s} {r['tool_calls']:5d} {r['distinct_calls']:8d} "
              f"{r['repeated_calls']:8d} {r['errors']:6d} {r['truncated']:9d}  {'; '.join(r['causes'])}")
    return rows


if __name__ == "__main__":
    main(*sys.argv[1:])
