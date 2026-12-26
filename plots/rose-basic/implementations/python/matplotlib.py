""" anyplot.ai
rose-basic: Basic Rose Chart
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — position 1 is always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Columns: set these to your table's column names
MONTH = "Month"  # role: category
SPECIES = "Species in flower"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("flowering.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        SPECIES: [33, 30, 52, 79, 104, 118, 111, 96, 74, 55, 41, 35],
    }
)

# Plot: reads only df and the constants above
categories = df[MONTH].tolist()
values = df[SPECIES].to_numpy(dtype=float)

# Equal-angle segments, one per category
n_categories = len(categories)
angles = np.linspace(0, 2 * np.pi, n_categories, endpoint=False)

# Square canvas (2400x2400 px at 400 dpi). The axes reach a little past the outer ring so that ring is
# drawn like the others; the ring itself spans ~78 % of the width, leaving room for the month names above and below
RING_SPAN = 0.78
LIMIT_PAD = 1.04
fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
half = RING_SPAN * LIMIT_PAD / 2
ax = fig.add_axes([0.5 - half, 0.465 - half, 2 * half, 2 * half], projection="polar", facecolor=PAGE_BG)

# Orientation - set BEFORE plotting
ax.set_theta_zero_location("N")  # 12 o'clock start
ax.set_theta_direction(-1)  # Clockwise

# Wedges span the full sector; a hairline in the page color is the gap between neighbours
width = 2 * np.pi / n_categories
ax.set_axisbelow(True)
ax.bar(angles, np.nan_to_num(values), width=width, bottom=0, color=BRAND, edgecolor=PAGE_BG, linewidth=0.8)

# Rings every 40 species up to the one that holds the peak; no spokes, no outer circle
ring_step = 40
outer = ring_step * np.ceil(np.nanmax(values) / ring_step)
rings = np.arange(ring_step, outer + 1, ring_step)
ax.set_ylim(0, outer * LIMIT_PAD)
ax.set_yticks(rings)
ax.yaxis.grid(True, color=INK, alpha=0.14, linestyle="-", linewidth=1)
ax.xaxis.grid(False)
ax.spines["polar"].set_visible(False)

# Month names just outside the last ring
ax.set_xticks(angles)
ax.set_xticklabels(categories, fontsize=10, fontweight="bold", color=INK_SOFT)
ax.tick_params(axis="x", pad=5)

# Ring numbers centered on their ring in the gap between the first two wedges
ax.set_rlabel_position(15)
ax.tick_params(axis="y", labelsize=8, colors=INK_MUTED)
for label in ax.get_yticklabels():
    label.set_horizontalalignment("center")
    label.set_verticalalignment("center")

# Title and subtitle; fontsize fits the square canvas
fig.text(
    0.5,
    0.98,
    "rose-basic · python · matplotlib · anyplot.ai",
    ha="center",
    va="center",
    fontsize=12,
    fontweight="bold",
    color=INK,
)
fig.text(0.5, 0.947, "Plant species in flower by month", ha="center", va="center", fontsize=10, color=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
