"""anyplot.ai
area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
Library: seaborn 0.13.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import seaborn.objects as so


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Stage"  # role: stage
COUNT = "Cumulative items"  # role: count
WIP = "Items in stage"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("flow.csv")
# 90-day Kanban board simulation: cumulative items that have entered or passed each stage
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-01-15", periods=n_days, freq="D")

# Each stage lags and is capped by upstream
backlog_cum = np.cumsum(np.random.poisson(6, n_days)).astype(float)
analysis_cum = np.minimum(backlog_cum, np.cumsum(np.random.poisson(5, n_days)).astype(float))
dev_cum = np.minimum(analysis_cum, np.cumsum(np.random.poisson(4.3, n_days)).astype(float))
testing_cum = np.minimum(dev_cum, np.cumsum(np.random.poisson(3.6, n_days)).astype(float))
done_cum = np.minimum(testing_cum, np.cumsum(np.random.poisson(3.0, n_days)).astype(float))

stages = ["Backlog", "Analysis", "Development", "Testing", "Done"]
df = pd.DataFrame(
    {
        DATE: np.tile(dates, len(stages)),
        STAGE: np.repeat(stages, n_days),
        COUNT: np.concatenate([backlog_cum, analysis_cum, dev_cum, testing_cum, done_cum]),
    }
)

# Plot: reads only df and the constants above
# Workflow order is the data's order, earliest stage first; stacking runs bottom-up
stage_order = list(df[STAGE].dropna().unique())
bottom_up = stage_order[::-1]
stage_colors = {stage: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, stage in enumerate(bottom_up)}

# WIP per stage = its cumulative count minus the next stage's (band thickness)
table = df.pivot_table(index=DATE, columns=STAGE, values=COUNT, sort=False).reindex(columns=stage_order)
downstream = table.shift(-1, axis=1)
downstream.iloc[:, -1] = 0.0
wip = (table - downstream)[bottom_up].reset_index().melt(id_vars=DATE, var_name=STAGE, value_name=WIP)
wip[STAGE] = pd.Categorical(wip[STAGE], categories=bottom_up, ordered=True)

# seaborn's objects interface stacks Area marks bottom-up per CFD convention; the
# custom legend below (not the built-in one) mirrors the visual stack order
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

(
    so.Plot(wip, x=DATE, y=WIP, color=STAGE)
    .add(so.Area(alpha=0.85, edgewidth=0), so.Stack(), legend=False)
    .scale(color=so.Nominal(stage_colors, order=bottom_up))
    .on(ax)
    .plot()
)

# Annotate the widest in-progress band (every stage but the last) at the latest date
if len(stage_order) > 1:
    bottleneck = (table - downstream).iloc[-1, :-1].idxmax()
    annot_row = int(len(table) * 0.83)
    annot_top = table[bottleneck].iloc[annot_row]
    annot_bottom = downstream[bottleneck].iloc[annot_row]
    ax.annotate(
        f"{bottleneck} bottleneck",
        xy=(table.index[annot_row], (annot_top + annot_bottom) / 2),
        xytext=(-95, 18),
        textcoords="offset points",
        fontsize=9,
        color=INK,
        arrowprops={"arrowstyle": "->", "color": INK, "lw": 1.2},
    )

# Style
ax.set_xlabel(DATE, fontsize=11, color=INK)
ax.set_ylabel(COUNT, fontsize=11, color=INK)
ax.set_title("area-cumulative-flow · python · seaborn · anyplot.ai", fontsize=13, fontweight="medium", color=INK)

ax.tick_params(axis="both", labelsize=9, colors=INK_SOFT)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0, interval=2))
plt.setp(ax.xaxis.get_majorticklabels(), rotation=30, ha="right")

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.10, linewidth=0.8, color=INK)

# Legend in visual order — Backlog at top matches its position in the chart
legend_handles = [mpatches.Patch(facecolor=stage_colors[stage], alpha=0.85, label=stage) for stage in stage_order]
ax.legend(
    handles=legend_handles,
    loc="upper left",
    fontsize=9,
    framealpha=0.9,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK,
)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
