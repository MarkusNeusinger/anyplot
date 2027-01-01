"""anyplot.ai
waterfall-basic: Basic Waterfall Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Patch


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic roles: brand green for increases, red for decreases, blue for the start/end totals
COLOR_UP, COLOR_DOWN, COLOR_TOTAL = IMPRINT_PALETTE[0], IMPRINT_PALETTE[4], IMPRINT_PALETTE[2]

# Style: theme-adaptive chrome via seaborn's rc override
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
        "grid.alpha": 0.12,
    },
)

# Columns: set these to your table's column names
STEP = "Step"  # role: category
AMOUNT = "Amount ($)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("steps.csv")
# First row is the start total, last row the end total, the rows between are the changes.
df = pd.DataFrame(
    {
        STEP: ["Starting Balance", "Sales", "Returns", "COGS", "Operating Costs", "Taxes", "Ending Balance"],
        AMOUNT: [100000, 150000, -25000, -60000, -30000, -18000, 117000],
    }
)

# Plot: reads only df and the constants above
values = df[AMOUNT].to_numpy(dtype=float)
n_steps = len(df)
is_total = np.zeros(n_steps, dtype=bool)
is_total[[0, -1]] = True

# Running totals: the start total opens at zero, each change floats from the previous total,
# the end total rises from zero to its own value
ends = np.append(np.cumsum(values[:-1]), values[-1])
starts = np.concatenate([[0.0], ends[:-2], [0.0]])
tops = np.maximum(starts, ends)
offset_unit = ends.max() * 0.016  # vertical gap between a bar and its label

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bar_width = 0.6
heights = np.abs(ends - starts)
bases = np.minimum(starts, ends)
bar_colors = [COLOR_TOTAL if t else (COLOR_UP if v > 0 else COLOR_DOWN) for t, v in zip(is_total, values, strict=True)]

# seaborn draws one bar per step from zero; each is then lifted to its base so the changes float
sns.barplot(
    x=df[STEP],
    y=heights,
    hue=df[STEP],
    palette=bar_colors,
    width=bar_width,
    saturation=1,
    edgecolor=PAGE_BG,
    linewidth=1.2,
    legend=False,
    ax=ax,
)
for bar, base in zip(ax.patches, bases, strict=True):
    bar.set_y(base)

for idx in range(n_steps):
    # Connecting line to the next bar, emphasizing the cumulative flow
    if idx < n_steps - 1:
        sns.lineplot(
            x=[idx + bar_width / 2, idx + 1 - bar_width / 2],
            y=[ends[idx], ends[idx]],
            ax=ax,
            color=INK_SOFT,
            linewidth=1.2,
            linestyle="--",
            alpha=0.6,
            legend=False,
        )

    # Totals carry their value; changes carry the signed delta plus the running total above it
    if is_total[idx]:
        ax.text(
            idx,
            tops[idx] + offset_unit,
            f"${ends[idx]:,.0f}",
            ha="center",
            va="bottom",
            fontsize=9,
            color=INK,
            fontweight="medium",
        )
    else:
        ax.text(
            idx,
            tops[idx] + offset_unit,
            f"{'+' if values[idx] > 0 else '-'}${abs(values[idx]):,.0f}",
            ha="center",
            va="bottom",
            fontsize=9,
            color=INK,
            fontweight="medium",
        )
        ax.text(
            idx,
            tops[idx] + offset_unit * 4,
            f"Total: ${ends[idx]:,.0f}",
            ha="center",
            va="bottom",
            fontsize=7,
            color=INK_SOFT,
        )

# Style
ax.set_xticks(range(n_steps))
ax.set_xticklabels(df[STEP], fontsize=8, rotation=20, ha="right")
ax.set_xlabel("")
ax.set_ylabel(AMOUNT, fontsize=10, color=INK)
title = "Quarterly Financial Breakdown · waterfall-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=10, fontweight="medium", color=INK, pad=14)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="x", length=0)
sns.despine(ax=ax)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.set_ylim(0, np.nanmax(tops) * 1.25)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}K"))

# Legend clarifying the increase/decrease/total color convention
legend_handles = [
    Patch(facecolor=COLOR_UP, label="Increase"),
    Patch(facecolor=COLOR_DOWN, label="Decrease"),
    Patch(facecolor=COLOR_TOTAL, label="Total"),
]
ax.legend(handles=legend_handles, loc="upper right", fontsize=8, frameon=False, labelcolor=INK)

# Save: bbox_inches stays default (None) so figsize x dpi hits the exact canvas target
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
