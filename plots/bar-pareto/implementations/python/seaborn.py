""" anyplot.ai
bar-pareto: Pareto Chart with Cumulative Line
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — dominant bars (≤80%)
LINE_COLOR = "#AE3030"  # Imprint semantic red — cumulative threshold line
# Right-axis chrome: red on light; on dark, red text and the reference line fade, so use theme ink
IS_LIGHT = THEME == "light"
AXIS2_TITLE = LINE_COLOR if IS_LIGHT else INK
AXIS2_TEXT = LINE_COLOR if IS_LIGHT else INK_SOFT
REF_LINE = LINE_COLOR if IS_LIGHT else INK
REF_ALPHA = 0.55 if IS_LIGHT else 1.0
NOTE_ALPHA = 0.85 if IS_LIGHT else 1.0

# Apply seaborn theme with explicit RC overrides, then context for font hierarchy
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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)
sns.set_context("notebook", font_scale=0.8)

# Constants
THRESHOLD = 80  # Pareto 80/20 reference, in percent of the total

# Columns: set these to your table's column names
DEFECT = "Defect type"  # role: category
COUNT = "Frequency (count)"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("defects.csv")
df = pd.DataFrame(
    {
        DEFECT: [
            "Paint blistering",
            "Surface scratches",
            "Dents",
            "Weld flaws",
            "Cracks",
            "Rework marks",
            "Discoloration",
            "Contamination",
            "Burrs",
            "Edge chips",
        ],
        COUNT: [156, 124, 93, 71, 58, 37, 24, 16, 10, 7],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(COUNT, ascending=False).reset_index(drop=True)
cumulative_pct = df[COUNT].cumsum() / df[COUNT].sum() * 100
is_vital = cumulative_pct <= THRESHOLD
n_vital = int(is_vital.sum())

# Bar colors via seaborn palette API: vital few → brand green; tail → muted
bar_palette = sns.color_palette([BRAND if vital else INK_MUTED for vital in is_vital])

# Canvas — 3200 × 1800 px landscape (hard contract: figsize=(8,4.5) × dpi=400)
fig, ax1 = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax1.set_facecolor(PAGE_BG)

# Bars
sns.barplot(data=df, x=DEFECT, y=COUNT, hue=DEFECT, palette=bar_palette, legend=False, width=0.72, ax=ax1)

# Count annotations above each bar (fontsize=8 for safer mobile readability)
for i, count in enumerate(df[COUNT]):
    ax1.text(
        i,
        count + df[COUNT].max() * 0.02,
        str(int(count)),
        ha="center",
        va="bottom",
        fontsize=8,
        fontweight="bold",
        color=BRAND if is_vital.iloc[i] else INK_MUTED,
    )

# Primary axis styling
ax1.set_xlabel(DEFECT, fontsize=10, color=INK)
ax1.set_ylabel(COUNT, fontsize=10, color=INK)
ax1.tick_params(axis="x", labelsize=8, colors=INK_SOFT, rotation=28)
ax1.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax1.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax1.set_axisbelow(True)
ax1.set_ylim(0, df[COUNT].max() * 1.22)
sns.despine(ax=ax1, top=True, right=True)

# Secondary y-axis — cumulative percentage
ax2 = ax1.twinx()
ax2.patch.set_alpha(0)  # transparent so ax1 background shows through

# Cumulative line — seaborn lineplot with DataFrame, explicit sort/estimator control
line_df = pd.DataFrame({"x": range(len(df)), "cumulative_pct": cumulative_pct})
sns.lineplot(
    data=line_df,
    x="x",
    y="cumulative_pct",
    color=LINE_COLOR,
    marker="o",
    markersize=5,
    linewidth=2.5,
    sort=False,
    estimator=None,
    ax=ax2,
)
for line in ax2.get_lines():
    line.set_markeredgecolor(PAGE_BG)
    line.set_markeredgewidth(1.5)

ax2.set_ylabel("Cumulative %", fontsize=10, color=AXIS2_TITLE)
ax2.set_ylim(0, 110)
ax2.tick_params(axis="y", labelsize=8, colors=AXIS2_TEXT)
ax2.yaxis.grid(False)
sns.despine(ax=ax2, top=True, left=True, right=False)
ax2.spines["right"].set_color(LINE_COLOR)

# 80% reference line
ax2.axhline(y=THRESHOLD, color=REF_LINE, linestyle="--", linewidth=1.2, alpha=REF_ALPHA)
ax2.text(len(df) - 0.5, THRESHOLD + 2, f"{THRESHOLD}%", fontsize=8, color=AXIS2_TEXT, ha="right", va="bottom")

# Narrative annotation: 4 categories drive 75% of defects — Pareto insight at crossover
ax2.text(
    n_vital - 1.5,
    THRESHOLD + 10,
    f"top {n_vital} → {cumulative_pct.iloc[n_vital - 1]:.0f}% of defects",
    fontsize=7.5,
    color=AXIS2_TEXT,
    ha="center",
    va="bottom",
    alpha=NOTE_ALPHA,
    style="italic",
)

# Title
title = "bar-pareto · python · seaborn · anyplot.ai"
ax1.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)

fig.subplots_adjust(left=0.08, right=0.88, top=0.93, bottom=0.22)

# Save — no bbox_inches so figsize × dpi lands on exact 3200 × 1800
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
