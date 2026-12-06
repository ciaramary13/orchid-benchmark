"""Charts for the pilot-2 report (static PNGs, for the PDF).

    python -m harness.report_charts [extra review dir]   # e.g. Ciara's reviews before PR #26 merges

Writes review/figures/:
- pass_rates.png: pass@1 per model with 95% intervals, automatic vs hand-checked;
- categories.png: pass@1 by task category and model (automatic);
- consistency.png: per model, how many of the 30 tasks passed 3, 2, 1 or 0 of their 3 runs;
- failure_causes.png: first-failure cause of every failed run, both authors' reviews combined.

Hand-checked = runs with no JSON block that the task authors found correct (HAND_CORRECT).
Colours: the dataviz reference palette's first four categorical slots, one per model, fixed order.
"""

import csv
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from harness.repeat_report import summarise  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "review" / "figures"

MODELS = [  # fixed order: identity, not rank
    ("openai/gpt-6.1-sol", "GPT-6.1 Sol", "#2a78d6"),
    ("anthropic/claude-sonnet-5.5", "Claude Sonnet 5.5", "#eb6834"),
    ("z-ai/glm-5.3", "GLM-5.3", "#1baf7a"),
    ("openai-api/orchid/orchid01", "ORCIDO1", "#eda100"),
]
SHORT = {"openai/gpt-6.1-sol": "gpt", "anthropic/claude-sonnet-5.5": "claude",
         "z-ai/glm-5.3": "glm", "openai-api/orchid/orchid01": "orchid01"}
INK, INK2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"

# No-JSON runs the task authors hand-checked and found correct.
from harness.hand_checks import HAND_CORRECT  # noqa: E402

# First-failure tags grouped for the chart.
CAUSE_GROUPS = [
    ("Arithmetic", {"arithmetic"}),
    ("Wrong method, period or arguments", {"wrong_tool_or_args", "wrong_period", "wrong_definition"}),
    ("Ran out of messages", {"gave_up_or_looped"}),
    ("Format only (no JSON)", {"format_no_json"}),
    ("Declined a task with an answer", {"wrongly_declined"}),
    ("API provider dropped arguments", {"provider_dropped_args"}),
]
CAUSE_COLOURS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#6250d6"]


def style(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name, out=OUT):
    out.mkdir(parents=True, exist_ok=True)
    fig.patch.set_facecolor(SURFACE)
    fig.savefig(out / name, dpi=200, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)


def load_runs(path=REPO / "review" / "pilot2_runs.csv"):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    for r in rows:
        r["epoch"] = int(r["epoch"])
        r["passed"] = r["passed"] == "True"
        r["hand_passed"] = r["passed"] or (r["model"], r["task_id"], r["epoch"]) in HAND_CORRECT
    return rows


def pass_rates(rows, out=OUT, hand=True):
    """hand=False: automatic grader only (when the no-JSON runs haven't all been hand-checked)."""
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    lows = []
    for i, (key, label, colour) in enumerate(MODELS):
        rs = [r for r in rows if r["model"] == key]
        series = ((-0.12, "passed", False), (0.12, "hand_passed", True)) if hand else ((0.0, "passed", True),)
        for dx, col, filled in series:
            m = summarise([{"task_id": r["task_id"], "passed": r[col]} for r in rs])
            lo, hi = m["pass_at_1_ci"]
            lows.append(lo)
            x = i + dx
            ax.plot([x, x], [100 * lo, 100 * hi], color=colour, linewidth=2, solid_capstyle="round")
            ax.plot(x, 100 * m["pass_at_1"], "o", markersize=8, markeredgewidth=2, color=colour,
                    markerfacecolor=colour if filled else SURFACE, markeredgecolor=colour)
            ax.annotate(f"{100 * m['pass_at_1']:.0f}%", (x, 100 * hi), textcoords="offset points",
                        xytext=(0, 4), ha="center", fontsize=8, color=INK2)
    ax.set_xticks(range(len(MODELS)), [label for _, label, _ in MODELS])
    ax.set_ylim(min(60, 10 * int((100 * min(lows) - 5) // 10)), 104)   # 60 unless an interval goes lower
    ax.set_ylabel("Share of single runs passing (pass@1), %", color=INK2, fontsize=9)
    if hand:
        ax.plot([], [], "o", color=INK2, markerfacecolor=SURFACE, label="Automatic grader")
        ax.plot([], [], "o", color=INK2, label="Hand-checked (no-JSON runs checked)")
        ax.legend(frameon=False, fontsize=8, loc="lower left", labelcolor=INK2)
    style(ax)
    per_model = len(rows) // len(MODELS)
    how = "" if hand else ", automatic grader"
    ax.set_title(f"Pass rate per model, with 95% intervals ({per_model} runs each{how})", loc="left", fontsize=11, color=INK)
    save(fig, "pass_rates.png", out)


def categories(rows, out=OUT):
    cats = ["lookup", "calculation", "screen", "analysis", "trap", "decline"]
    n_tasks = [len({r["task_id"] for r in rows if r["category"] == c}) for c in cats]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    width = 0.19
    for i, (key, label, colour) in enumerate(MODELS):
        vals = []
        for c in cats:
            rs = [r for r in rows if r["model"] == key and r["category"] == c]
            vals.append(100 * sum(r["passed"] for r in rs) / len(rs))
        xs = [j + (i - 1.5) * (width + 0.02) for j in range(len(cats))]
        ax.bar(xs, vals, width=width, color=colour, label=label, edgecolor=SURFACE, linewidth=1)
    ax.set_xticks(range(len(cats)),
                  [f"{c.capitalize()}\n({n} tasks)" for c, n in zip(cats, n_tasks)])
    ax.set_ylim(0, 105)
    ax.set_ylabel("pass@1, % (automatic)", color=INK2, fontsize=9)
    ax.legend(frameon=False, fontsize=8, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.18), labelcolor=INK2)
    style(ax)
    ax.set_title("Pass rate by task category (automatic grader)", loc="left", fontsize=11, color=INK)
    save(fig, "categories.png", out)


def consistency(rows, out=OUT):
    n_tasks = len({r["task_id"] for r in rows})
    shades = [("3 of 3", "#2a78d6"), ("2 of 3", "#86b6ef"), ("1 of 3", "#c9def8"), ("0 of 3", "#e1e0d9")]
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    labels = []
    for i, (key, label, _) in enumerate(MODELS):
        by_task = defaultdict(int)
        for r in rows:
            if r["model"] == key:
                by_task[r["task_id"]] += r["passed"]
        counts = Counter(by_task.values())
        left = 0
        for k, (name, colour) in zip((3, 2, 1, 0), shades):
            n = counts.get(k, 0)
            ax.barh(i, n, left=left, color=colour, edgecolor=SURFACE, linewidth=2, height=0.6,
                    label=name if i == 0 else None)
            if n >= 2:
                ax.text(left + n / 2, i, str(n), ha="center", va="center", fontsize=8,
                        color="#ffffff" if k == 3 else INK)
            left += n
        labels.append(label)
    ax.set_yticks(range(len(MODELS)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, n_tasks)
    ax.set_xlabel(f"Tasks (of {n_tasks})", color=INK2, fontsize=9)
    ax.legend(frameon=False, fontsize=8, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.25),
              labelcolor=INK2, title="Runs passed per task", title_fontsize=8)
    style(ax)
    ax.yaxis.grid(False)
    ax.set_title("Consistency: how many of each task's 3 runs passed (automatic)", loc="left", fontsize=11, color=INK)
    save(fig, "consistency.png", out)


def failure_causes(extra_dir=None):
    counts = {label: Counter() for _, label, _ in MODELS}
    tag_col = "first_failure_tag"
    for author in ("james", "ciara"):
        for key, label, _ in MODELS:
            name = f"failure_review_{author}_{SHORT[key]}.csv"
            path = REPO / "review" / name
            if not path.exists() and extra_dir:
                path = Path(extra_dir) / name
            if not path.exists():
                raise SystemExit(f"missing {name} (Ciara's review is in PR #26; pass a folder holding it)")
            for r in csv.DictReader(open(path, encoding="utf-8")):
                if r["cause (model / tool / API / harness)"].startswith("API"):
                    group = "API provider dropped arguments"   # whatever the tag, the provider caused it
                else:
                    group = next((g for g, tags in CAUSE_GROUPS if r[tag_col] in tags), r[tag_col])
                counts[label][group] += 1
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    for gi, ((group, _), colour) in enumerate(zip(CAUSE_GROUPS, CAUSE_COLOURS)):
        lefts = [sum(counts[label][g] for g, _ in CAUSE_GROUPS[:gi]) for _, label, _ in MODELS]
        vals = [counts[label][group] for _, label, _ in MODELS]
        ax.barh(range(len(MODELS)), vals, left=lefts, color=colour, edgecolor=SURFACE, linewidth=2,
                height=0.6, label=group)
    for i, (_, label, _) in enumerate(MODELS):
        total = sum(counts[label].values())
        ax.text(total + 0.4, i, str(total), va="center", fontsize=9, color=INK2)
    ax.set_yticks(range(len(MODELS)), [label for _, label, _ in MODELS])
    ax.invert_yaxis()
    ax.set_xlabel("Failed runs (all 30 tasks, both authors' reviews)", color=INK2, fontsize=9)
    ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.22), labelcolor=INK2)
    style(ax)
    ax.yaxis.grid(False)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_title("Why runs failed: first failure in each failed run", loc="left", fontsize=11, color=INK)
    save(fig, "failure_causes.png")
    return counts


def main(extra_dir=None):
    rows = load_runs()
    pass_rates(rows)
    categories(rows)
    consistency(rows)
    counts = failure_causes(extra_dir)
    for label, c in counts.items():
        print(label, dict(c), sum(c.values()))
    print(f"Wrote charts to {OUT.relative_to(REPO)}/")


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else None)
