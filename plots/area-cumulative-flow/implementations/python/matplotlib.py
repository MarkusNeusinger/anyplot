"""anyplot.ai
area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
Library: matplotlib 3.11.1 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import sys


# Prevent this file from shadowing the installed matplotlib package when run
# from its own directory (sys.path[0] would otherwise resolve to this file).
sys.path.pop(0)

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions; the bottom band (latest stage) takes position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Stage"  # role: stage
COUNT = "Cumulative Items"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("flow.csv")
# One row per date and stage, stages listed in workflow order (earliest first).
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-01-02", periods=n_days, freq="D")
t = np.arange(n_days)

# Done: S-curve, accelerates through the sprint
done_raw = 120 * (1 / (1 + np.exp(-(t - 55) / 12)))
done_raw -= done_raw[0]
done = np.maximum.accumulate(np.maximum(np.round(done_raw + np.random.normal(0, 1.5, n_days)).astype(int), 0))

# Testing: widens as a bottleneck builds from day 15-60, then drains
wip_testing = np.zeros(n_days)
wip_testing[15:60] = np.linspace(0, 28, 45) + np.random.normal(0, 1.5, 45)
wip_testing[60:] = np.linspace(28, 12, n_days - 60) + np.random.normal(0, 1.0, n_days - 60)
wip_testing = np.round(np.maximum(wip_testing, 0)).astype(int)
testing = np.maximum.accumulate(done + wip_testing)

# Development: steady ~14 items, slight oscillation
wip_dev = np.round(14 + 4 * np.sin(2 * np.pi * t / 28) + np.random.normal(0, 1.5, n_days)).astype(int)
wip_dev[:12] = np.round(np.linspace(0, 14, 12)).astype(int)
wip_dev = np.maximum(wip_dev, 2)
development = np.maximum.accumulate(testing + wip_dev)

# Analysis: small buffer of ~8 items
wip_analysis = np.round(8 + np.random.normal(0, 1.2, n_days)).astype(int)
wip_analysis[:7] = np.round(np.linspace(0, 8, 7)).astype(int)
wip_analysis = np.maximum(wip_analysis, 1)
analysis = np.maximum.accumulate(development + wip_analysis)

# Backlog: grows as new work arrives faster than it is pulled
wip_backlog = np.round(22 + np.linspace(0, 12, n_days) + np.random.normal(0, 2.0, n_days)).astype(int)
wip_backlog[:5] = np.round(np.linspace(5, 22, 5)).astype(int)
wip_backlog = np.maximum(wip_backlog, 5)
backlog = np.maximum.accumulate(analysis + wip_backlog)

counts = {"Backlog": backlog, "Analysis": analysis, "Development": development, "Testing": testing, "Done": done}
df = pd.DataFrame(
    {
        DATE: np.tile(dates, len(counts)),
        STAGE: np.repeat(list(counts), n_days),
        COUNT: np.concatenate(list(counts.values())),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=DATE, columns=STAGE, values=COUNT, sort=False)
dates = table.index
stages = list(table.columns)[::-1]  # bottom to top: latest stage first
# Each band is the WIP of its stage: its boundary minus the boundary of the next stage
wip = pd.DataFrame(
    {s: (table[s] - table[stages[i - 1]] if i else table[s]).clip(lower=0) for i, s in enumerate(stages)}
)

# Peak of the widest intermediate stage's band (a bottleneck): drives the callout and the shaded window
middle = stages[1:-1] or stages
bottleneck = wip[middle].max().idxmax()
peak_idx = int(np.nanargmax(wip[bottleneck].to_numpy(dtype=float)))
peak_wip = int(round(wip[bottleneck].iloc[peak_idx]))
peak_top = float(table[bottleneck].iloc[peak_idx])
build_start = int(np.argmax(wip[bottleneck].to_numpy(dtype=float) > 0))
stack_top = float(np.nanmax(table.to_numpy(dtype=float)))

# Canvas: canonical 3200x1800 landscape (figsize x dpi = 8 x 400, 4.5 x 400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.stackplot(
    dates, [wip[s] for s in stages], labels=stages, colors=IMPRINT_PALETTE, alpha=0.88, edgecolor=INK, linewidth=0.5
)

# Style
title = "Sprint Kanban Board · area-cumulative-flow · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_xlabel(DATE, fontsize=10, color=INK)
ax.set_ylabel(COUNT, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)

# X-axis: bi-weekly date ticks
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
plt.setp(ax.get_xticklabels(), rotation=30, ha="right", color=INK_SOFT)
plt.setp(ax.get_yticklabels(), color=INK_SOFT)

ax.set_xlim(dates[0], dates[-1])

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

# Grid (y-axis only, subtle)
ax.yaxis.grid(True, alpha=0.18, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Shaded region highlighting the bottleneck build-up, from the first day the
# stage holds work to its peak. Tint drawn from INK rather than a categorical
# data color, with a theme-adaptive alpha, so the highlight carries similar
# visual weight in both themes
highlight_alpha = 0.06 if THEME == "light" else 0.10
ax.axvspan(dates[build_start], dates[peak_idx], alpha=highlight_alpha, color=INK, zorder=0)

# Arrow-annotated callout quantifying the bottleneck peak, with an elevated box
# for typographic hierarchy beyond the title/axis/tick levels
ax.annotate(
    f"{bottleneck} WIP peaks at {peak_wip} items",
    xy=(dates[peak_idx], peak_top),
    xytext=(dates[min(peak_idx + len(dates) // 6, len(dates) - 1)], peak_top + stack_top * 0.235),
    ha="left",
    va="center",
    fontsize=9,
    color=INK_SOFT,
    style="italic",
    arrowprops={"arrowstyle": "-|>", "color": INK_SOFT, "lw": 1.2, "shrinkA": 2, "shrinkB": 4},
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.92, "boxstyle": "round,pad=0.35"},
)

# Legend — reversed so Backlog appears at top, matching visual stacking order
handles, labels = ax.get_legend_handles_labels()
leg = ax.legend(handles[::-1], labels[::-1], loc="upper left", fontsize=8, framealpha=0.92)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

plt.tight_layout()
_out = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"plot-{THEME}.png")
plt.savefig(_out, dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None) — see canvas contract
