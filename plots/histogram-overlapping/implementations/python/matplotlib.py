"""anyplot.ai
histogram-overlapping: Overlapping Histograms
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SALARY = "Annual Salary ($)"  # role: values
DEPARTMENT = "Department"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("salaries.csv")
# Comparing salary distributions across three departments
np.random.seed(42)
engineering = np.random.normal(95000, 12000, 200)  # higher salaries, tighter distribution
marketing = np.random.normal(75000, 18000, 180)  # moderate salaries, wider spread
# lower base pay plus a smaller high-commission cohort: a light second mode
sales = np.concatenate([np.random.normal(60000, 14000, 180), np.random.normal(105000, 11000, 40)])
df = pd.DataFrame(
    {
        SALARY: np.concatenate([engineering, marketing, sales]),
        DEPARTMENT: ["Engineering"] * len(engineering) + ["Marketing"] * len(marketing) + ["Sales"] * len(sales),
    }
)

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# One set of bin edges for all groups, padded to a round 10k step around the data
lo = np.floor(df[SALARY].min() / 10000) * 10000
hi = np.ceil(df[SALARY].max() / 10000) * 10000
bins = np.linspace(lo, hi, 35)

# Overlapping histograms as filled steps - a single continuous outline per
# group reads more clearly than per-bar edges once fills stack on top of
# each other, and keeps the silhouette of each distribution legible.
for i, (name, rows) in enumerate(df.groupby(DEPARTMENT, sort=False)):
    color = IMPRINT_PALETTE[i]
    ax.hist(
        rows[SALARY],
        bins=bins,
        alpha=0.4,
        label=name,
        color=color,
        histtype="stepfilled",
        edgecolor=color,
        linewidth=1.8,
    )
    ax.axvline(rows[SALARY].mean(), color=color, linestyle=":", linewidth=1.3, alpha=0.9)

# Labels and styling
title = "histogram-overlapping · python · matplotlib · anyplot.ai"
ax.set_xlabel(SALARY, fontsize=10, color=INK)
ax.set_ylabel("Number of Employees", fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Grid - y-axis only, subtle
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Remove top and right spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Format x-axis with thousands separator
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f"{x / 1000:.0f}k"))

# Callout: the gap between the groups with the highest and lowest mean
means = df.groupby(DEPARTMENT, sort=False)[SALARY].mean()
eng_mean, sales_mean = means.max(), means.min()
headroom = ax.get_ylim()[1] * 1.15
ax.set_ylim(top=headroom)
callout_y = headroom * 0.94
ax.annotate(
    "",
    xy=(eng_mean, callout_y),
    xytext=(sales_mean, callout_y),
    arrowprops={"arrowstyle": "<->", "color": INK_SOFT, "linewidth": 1.2},
)
ax.annotate(
    f"${(eng_mean - sales_mean) / 1000:.0f}k mean gap",
    xy=((eng_mean + sales_mean) / 2, callout_y),
    xytext=(0, 6),
    textcoords="offset points",
    ha="center",
    fontsize=8,
    color=INK,
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.8, "alpha": 0.9, "boxstyle": "round,pad=0.3"},
)

# Legend styling
handles, labels = ax.get_legend_handles_labels()
handles.append(Line2D([], [], color=INK_SOFT, linestyle=":", linewidth=1.3))
labels.append("Group mean (dotted)")
leg = ax.legend(handles, labels, title=DEPARTMENT, fontsize=8, title_fontsize=8, loc="upper right")
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    leg.get_frame().set_linewidth(0.8)
    plt.setp(leg.get_texts(), color=INK_SOFT)
    leg.get_title().set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
