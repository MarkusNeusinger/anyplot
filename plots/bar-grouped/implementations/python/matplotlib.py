""" anyplot.ai
bar-grouped: Grouped Bar Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os

import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order (position 1 is always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NEAR_TIE = 0.05  # a gap below this share of the tallest bar counts as a near-tie

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: category
PRODUCT_LINE = "Product line"  # role: group
SALES = "Sales (Thousands USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        QUARTER: ["Q1", "Q2", "Q3", "Q4"] * 3,
        PRODUCT_LINE: ["Electronics"] * 4 + ["Clothing"] * 4 + ["Home & Garden"] * 4,
        SALES: [245, 312, 287, 425, 178, 195, 285, 310, 125, 210, 195, 165],
    }
)

# Plot
table = df.pivot_table(index=QUARTER, columns=PRODUCT_LINE, values=SALES, sort=False)
x = np.arange(len(table.index))
n_groups = len(table.columns)
bar_width = 0.75 / n_groups
offsets = (np.arange(n_groups) - (n_groups - 1) / 2) * bar_width
max_value = np.nanmax(table.to_numpy(dtype=float, na_value=np.nan))
top_per_category = table.max(axis=1)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bars = []
for i, group in enumerate(table.columns):
    bar = ax.bar(
        x + offsets[i],
        table[group],
        bar_width,
        label=group,
        color=IMPRINT_PALETTE[i],
        edgecolor=INK_SOFT,
        linewidth=1.0,
    )
    bars.append(bar)

    # Drop shadow for depth, via matplotlib's native path-effect
    for rect in bar:
        rect.set_path_effects([patheffects.withSimplePatchShadow(offset=(4, -4), shadow_rgbFace="#000000", alpha=0.30)])

# Value labels and top-performer markers
for bar_group in bars:
    for j, bar in enumerate(bar_group):
        height = bar.get_height()
        is_max = height == top_per_category.iloc[j]

        ax.scatter(
            bar.get_x() + bar.get_width() / 2,
            height,
            s=60 if is_max else 34,
            color=bar.get_facecolor(),
            edgecolors=INK_SOFT,
            linewidth=1.0 if is_max else 0.6,
            alpha=1.0 if is_max else 0.6,
            zorder=3,
        )
        ax.annotate(
            f"{int(height)}",
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 6),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
            color=INK,
            fontweight="bold" if is_max else "normal",
            zorder=4,
        )

# Callout: the category whose two leading groups are closest, drawn only when the gap is a near-tie
if n_groups > 1:
    values = np.nan_to_num(table.to_numpy(dtype=float, na_value=np.nan), nan=-np.inf)
    ranked = np.sort(values, axis=1)
    gaps = ranked[:, -1] - ranked[:, -2]
    tie = int(np.argmin(gaps))
    if gaps[tie] <= NEAR_TIE * max_value:
        top_i, second_i = np.argsort(values[tie])[::-1][:2]
        x1, x2 = x[tie] + offsets[top_i], x[tie] + offsets[second_i]
        top_y = values[tie, top_i] + max_value * 0.08
        second_y = values[tie, second_i] + max_value * 0.08
        bracket_y = max(top_y, second_y) + max_value * 0.04
        ax.plot([x1, x1, x2, x2], [top_y, bracket_y, bracket_y, second_y], color=INK_MUTED, linewidth=1.0, zorder=5)
        ax.text(
            (x1 + x2) / 2,
            bracket_y + max_value * 0.015,
            f"Near-tie in {table.index[tie]}",
            ha="center",
            va="bottom",
            fontsize=8,
            color=INK_SOFT,
            style="italic",
            zorder=5,
        )

# Style
title = "bar-grouped · python · matplotlib · anyplot.ai"
title_fontsize = round(13 * 67 / len(title)) if len(title) > 67 else 13
ax.set_title(title, fontsize=title_fontsize, fontweight="bold", color=INK)
ax.set_xlabel(QUARTER, fontsize=10, color=INK)
ax.set_ylabel(SALES, fontsize=10, color=INK)

ax.set_xticks(x, table.index, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

# Legend, theme-adaptive
leg = ax.legend(fontsize=8, loc="upper left", framealpha=0.95)
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    leg.get_frame().set_linewidth(0.8)
    plt.setp(leg.get_texts(), color=INK_SOFT)

# Grid
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

ax.set_ylim(0, max_value * 1.15)

fig.subplots_adjust(left=0.075, right=0.985, top=0.91, bottom=0.11)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
