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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Stage"  # role: stage
COUNT = "Cumulative Items"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("flow.csv")
# One row per date and stage, stages listed in workflow order (earliest first);
# COUNT is the cumulative number of items that have entered or passed that stage.
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-01-02", periods=n_days, freq="D")
t = np.arange(n_days)

# Done: S-curve — accelerates through the sprint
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

# Backlog: grows as new work arrives faster than it's pulled
wip_backlog = np.round(22 + np.linspace(0, 12, n_days) + np.random.normal(0, 2.0, n_days)).astype(int)
wip_backlog[:5] = np.round(np.linspace(5, 22, 5)).astype(int)
wip_backlog = np.maximum(wip_backlog, 5)
backlog = np.maximum.accumulate(analysis + wip_backlog)

stages = ["Backlog", "Analysis", "Development", "Testing", "Done"]
df = pd.DataFrame(
    {
        DATE: np.tile(dates, len(stages)),
        STAGE: np.repeat(stages, n_days),
        COUNT: np.concatenate([backlog, analysis, development, testing, done]),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=DATE, columns=STAGE, values=COUNT, sort=False)
stage_order = list(dict.fromkeys(df[STAGE]))  # workflow order, earliest stage first
table = table[stage_order[::-1]]  # bottom to top: latest stage first
bands = table.diff(axis=1).fillna(table)  # vertical thickness of each band = items in that stage

# Callout target: the in-progress stage whose work in progress swings the most, at its peak
# (the first column is the finished total, not work in progress)
in_progress = bands.columns[1:] if len(bands.columns) > 1 else bands.columns
bottleneck = (bands[in_progress].max() - bands[in_progress].min()).idxmax()
peak_date = bands[bottleneck].idxmax()
peak_wip = int(bands[bottleneck].max())
peak_top = float(table.loc[peak_date, bottleneck])
build_start = bands.index[(bands[bottleneck] > 0).to_numpy().argmax()]
stack_top = float(np.nanmax(table.to_numpy()))

# Plot — canonical 3200x1800 landscape canvas (figsize x dpi = 8 x 400, 4.5 x 400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.stackplot(
    bands.index,
    bands.to_numpy().T,
    labels=bands.columns,
    colors=IMPRINT_PALETTE[: len(bands.columns)],
    alpha=0.88,
    edgecolor=INK,
    linewidth=0.5,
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

ax.set_xlim(bands.index[0], bands.index[-1])
ax.set_ylim(0, stack_top * 1.12)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

# Grid (y-axis only, subtle)
ax.yaxis.grid(True, alpha=0.18, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Shaded region from where the bottleneck starts to build up to its peak — tint
# drawn from INK rather than a categorical data color, with a theme-adaptive
# alpha, so the highlight carries similar visual weight in both themes
highlight_alpha = 0.06 if THEME == "light" else 0.10
ax.axvspan(build_start, peak_date, alpha=highlight_alpha, color=INK, zorder=0)

# Arrow-annotated callout quantifying the bottleneck peak, placed in the free
# space above the stack and inside the axes
ax.annotate(
    f"{bottleneck} WIP peaks at {peak_wip} items",
    xy=(peak_date, peak_top),
    xytext=(peak_date - pd.Timedelta(days=6), stack_top * 1.06),
    ha="right",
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
plt.savefig(
    f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG
)  # bbox_inches MUST stay default (None) — see canvas contract
