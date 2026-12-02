"""anyplot.ai
waterfall-basic: Basic Waterfall Chart
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-04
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

# Imprint palette, canonical order. Brand green for increases, matte red for
# decreases and blue for the start/end totals (spec calls out "blue or gray" for totals).
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND_GREEN, _, ACCENT_BLUE, _, ACCENT_RED, *_ = sns.color_palette(IMPRINT_PALETTE)

# Style — theme-adaptive chrome via seaborn's rc override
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
CATEGORY = "Step"  # role: category
VALUE = "Amount ($)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("breakdown.csv").
# The first row is the start total, the last row the end total, the rows between are the changes.
df = pd.DataFrame(
    {
        CATEGORY: ["Starting Balance", "Sales", "Returns", "COGS", "Operating Costs", "Taxes", "Net Profit"],
        VALUE: [100000, 150000, -25000, -60000, -30000, -18000, 117000],
    }
)

# Plot: reads only df and the constants above
amounts = df[VALUE].to_numpy(dtype=float)
n_bars = len(df)
is_total = np.zeros(n_bars, dtype=bool)
is_total[[0, -1]] = True

# Running total after each bar; the end total bar shows the table's own final value
ends = np.cumsum(np.where(is_total, 0, amounts))
ends[0] = amounts[0]
ends[-1] = amounts[-1]
starts = np.where(is_total, 0, ends - amounts)
tops = np.maximum(starts, ends)
peak = np.nanmax(tops)
colors = np.where(is_total, "total", np.where(amounts > 0, "up", "down"))
color_of = {"total": ACCENT_BLUE, "up": BRAND_GREEN, "down": ACCENT_RED}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bar_width = 0.6
ax.bar(
    np.arange(n_bars),
    np.abs(ends - starts),
    bar_width,
    bottom=np.minimum(starts, ends),
    color=[color_of[c] for c in colors],
    edgecolor=PAGE_BG,
    linewidth=1.2,
)

for idx in range(n_bars):
    # Connecting line to the next bar, emphasizing the cumulative flow
    if idx < n_bars - 1:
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

    # Per-step delta label above each bar, plus a lighter running-total
    # label above it for intermediate steps (spec: "Display running
    # total labels on or near bars for clarity").
    if is_total[idx]:
        ax.text(
            idx,
            tops[idx] + 0.016 * peak,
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
            tops[idx] + 0.016 * peak,
            f"${amounts[idx]:+,.0f}",
            ha="center",
            va="bottom",
            fontsize=9,
            color=INK,
            fontweight="medium",
        )
        ax.text(
            idx,
            tops[idx] + 0.06 * peak,
            f"Total: ${ends[idx]:,.0f}",
            ha="center",
            va="bottom",
            fontsize=7,
            color=INK_SOFT,
        )

# Style
ax.set_xticks(range(n_bars))
ax.set_xticklabels(df[CATEGORY], fontsize=8, rotation=20, ha="right")
ax.set_xlabel("")
ax.set_ylabel(VALUE, fontsize=10, color=INK)
title = "Quarterly Financial Breakdown · waterfall-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=10, fontweight="medium", color=INK, pad=14)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="x", length=0)
sns.despine(ax=ax)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.set_ylim(0, peak * 1.25)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x / 1000:.0f}K"))

# Legend clarifying the increase/decrease/total color convention
legend_handles = [
    Patch(facecolor=BRAND_GREEN, edgecolor="none", label="Increase"),
    Patch(facecolor=ACCENT_RED, edgecolor="none", label="Decrease"),
    Patch(facecolor=ACCENT_BLUE, edgecolor="none", label="Total"),
]
ax.legend(handles=legend_handles, loc="upper right", fontsize=8, frameon=False, labelcolor=INK)

# Save — bbox_inches MUST stay default (None) so figsize x dpi hits the exact canvas target
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
