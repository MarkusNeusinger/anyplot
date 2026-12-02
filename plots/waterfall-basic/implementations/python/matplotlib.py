""" anyplot.ai
waterfall-basic: Basic Waterfall Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: Imprint semantic anchors for waterfall bars
INCREASE_COLOR = IMPRINT_PALETTE[0]  # green: increase
DECREASE_COLOR = IMPRINT_PALETTE[4]  # red: decrease
TOTAL_COLOR = IMPRINT_PALETTE[2]  # blue: start and end totals

# Columns: set these to your table's column names
COMPONENT = "Budget Component"  # role: category
AMOUNT = "Amount ($K)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# First row is the start total, last row the end total, the rows between are the changes.
df = pd.DataFrame(
    {
        COMPONENT: ["Initial Budget", "Personnel", "Technology", "Marketing", "Contingency", "Savings", "Final Budget"],
        AMOUNT: [1000, -350, -200, -150, 100, 50, 450],
    }
)

# Plot: reads only df and the constants above
n = len(df)
x = np.arange(n)
bar_width = 0.6
changes = df[AMOUNT].to_numpy(dtype=float)
is_total = (x == 0) | (x == n - 1)

# Running total after each bar; the end total is the start plus all changes
running_total = np.cumsum(np.where(is_total, 0.0, changes))
running_total += changes[0]
running_total[0] = changes[0]
running_total[-1] = running_total[-2]
bar_bottom = np.where(is_total, 0.0, np.minimum(running_total, running_total - changes))
bar_height = np.where(is_total, running_total, np.abs(changes))
bar_colors = np.where(is_total, TOTAL_COLOR, np.where(changes >= 0, INCREASE_COLOR, DECREASE_COLOR))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bars = ax.bar(x, bar_height, width=bar_width, bottom=bar_bottom, color=bar_colors, edgecolor=INK_SOFT, linewidth=1.5)

# Connectors at the running total, with join markers
for i in range(n - 1):
    ends = [x[i] + bar_width / 2, x[i + 1] - bar_width / 2]
    level = [running_total[i], running_total[i]]
    ax.plot(ends, level, color=INK_SOFT, linestyle="--", linewidth=1.5, zorder=1)
    ax.scatter(ends, level, s=18, color=INK_SOFT, zorder=2)

# Change labels centered in each bar
bar_labels = [
    f"${v:,.0f}" if t else (f"+${v:,.0f}" if v >= 0 else f"-${abs(v):,.0f}")
    for v, t in zip(changes, is_total, strict=True)
]
label_texts = ax.bar_label(bars, labels=bar_labels, label_type="center", fontsize=9, fontweight="bold")
# Label ink follows the fill: light on the dark red and blue bars, dark on the green bars
for text, color in zip(label_texts, bar_colors, strict=True):
    text.set_color("#1A1A17" if color == INCREASE_COLOR else "#FAF8F1")

# Running total labels: above an increase, below a decrease, where the connector leaves the bar
span = running_total.max()
for i in range(1, n - 1):
    up = changes[i] >= 0
    ax.annotate(
        f"= ${running_total[i]:,.0f}",
        xy=(x[i], running_total[i]),
        xytext=(0, 4 if up else -4),
        textcoords="offset points",
        ha="center",
        va="bottom" if up else "top",
        fontsize=8,
        color=INK_SOFT,
    )

# Style
title = "waterfall-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(COMPONENT, fontsize=10, color=INK)
ax.set_ylabel(AMOUNT, fontsize=10, color=INK)
ax.set_xticks(x, df[COMPONENT], fontsize=8, rotation=15, ha="right", color=INK_SOFT)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.set_ylim(0, span * 1.12)

legend_elements = [
    Patch(facecolor=TOTAL_COLOR, edgecolor=INK_SOFT, label="Total", linewidth=1.5),
    Patch(facecolor=INCREASE_COLOR, edgecolor=INK_SOFT, label="Increase", linewidth=1.5),
    Patch(facecolor=DECREASE_COLOR, edgecolor=INK_SOFT, label="Decrease", linewidth=1.5),
]
leg = ax.legend(handles=legend_elements, fontsize=8, loc="upper right", framealpha=0.95)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
