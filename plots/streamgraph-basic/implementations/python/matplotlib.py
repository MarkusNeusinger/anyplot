"""anyplot.ai
streamgraph-basic: Basic Stream Graph
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.interpolate import make_interp_spline


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order, one per category in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: time
GENRE = "Genre"  # role: category
HOURS = "Streaming hours (millions)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("streaming.csv")
np.random.seed(42)
n_months = 24
idx = np.arange(n_months)
months = pd.date_range("2023-01-01", periods=n_months, freq="MS")

# Monthly streaming hours by music genre: diverse trend patterns
series = {
    "Pop": 50 + 10 * np.sin(idx / 6) + np.random.randn(n_months) * 3 + idx * 0.3,
    "Rock": 35 + 8 * np.cos(idx / 4) + np.random.randn(n_months) * 2,
    "Hip-Hop": 25 + idx * 0.8 + 5 * np.sin(idx / 3) + np.random.randn(n_months) * 3,
    "Electronic": 20 + 15 * np.sin((idx - 3) / 6 * np.pi) + np.random.randn(n_months) * 2,
    "Jazz": 18 - idx * 0.15 + 4 * np.cos(idx / 5) + np.random.randn(n_months) * 1.5,
    "Classical": 15 + 8 * np.cos(idx / 6 * np.pi) + np.random.randn(n_months) * 1.5,
}
df = pd.DataFrame(
    {
        MONTH: np.tile(months, len(series)),
        GENRE: np.repeat(list(series), n_months),
        HOURS: np.maximum(np.concatenate(list(series.values())), 5),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=MONTH, columns=GENRE, values=HOURS, sort=False)
table = table.interpolate(limit_direction="both")
categories = list(table.columns)
position = np.arange(len(table))

# Cubic spline interpolation gives smooth, flowing curves
position_fine = np.linspace(position[0], position[-1], 300)
data_smooth = np.array(
    [
        np.maximum(make_interp_spline(position, table[c], k=min(3, len(position) - 1))(position_fine), 1.0)
        for c in categories
    ]
)

# Inside-out layer ordering (Byron & Wattenberg): the highest-volume genre sits
# in the visual center with progressively smaller genres flanking it, so the
# dominant trend reads immediately without needing a text callout.
ranked = np.argsort(data_smooth.sum(axis=1))[::-1]
left_side, right_side = [], []
for rank, i in enumerate(ranked):
    (right_side if rank % 2 == 0 else left_side).append(i)
stack_order = left_side[::-1] + right_side

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Wiggle baseline keeps the stack centered on the middle axis with minimal slope change
ax.stackplot(
    position_fine,
    data_smooth[stack_order],
    labels=[categories[i] for i in stack_order],
    colors=[IMPRINT_PALETTE[i] for i in stack_order],
    baseline="wiggle",
    alpha=0.9,
    edgecolor=PAGE_BG,
    linewidth=1.2,
)

# Style
title = "streamgraph-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, color=INK, fontweight="medium")
ax.set_xlabel(f"{MONTH} ({table.index[0]:%b %Y} – {table.index[-1]:%b %Y})", fontsize=10, color=INK)

tick_positions = position[::3]
ax.set_xticks(tick_positions)
ax.set_xticklabels([f"{table.index[i]:%b}'{table.index[i]:%y}" for i in tick_positions], fontsize=8)
ax.tick_params(axis="x", colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_yticks([])
ax.set_ylabel(f"{HOURS} (layer thickness)", fontsize=10, color=INK)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)

ax.set_xlim(position_fine[0], position_fine[-1])

# Legend sits outside the axes (right margin): the streamgraph fills nearly
# the full plot height everywhere, so an inside legend would always cover data.
leg = ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8, framealpha=0.9, borderaxespad=0)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.04, right=0.84, top=0.88, bottom=0.16)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
