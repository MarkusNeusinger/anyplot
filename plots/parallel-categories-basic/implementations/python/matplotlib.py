"""anyplot.ai
parallel-categories-basic: Basic Parallel Categories Plot
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-13
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.path import Path


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group of the first dimension in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RIBBON_ALPHA = 0.55  # ribbon opacity, so overlapping ribbons stay readable
SEGMENT_GAP = 0.025  # vertical gap between category segments, as a share of the axis height
BOX_HALF_WIDTH = 0.055  # half the width of a category segment, in axes units

# Columns: set these to your table's column names, first = ribbon color
DIMENSIONS = ["Channel", "Category", "Outcome"]  # role: dimension_

# Data: replace this block with your own table, for example df = pd.read_csv("sessions.csv")
rng = np.random.default_rng(42)
n_sessions = 500
channels = ["Online", "Store", "Mobile"]
categories = ["Electronics", "Clothing", "Home", "Sports"]
outcomes = ["Purchased", "Returned", "Abandoned"]
category_share = {
    "Online": [0.40, 0.30, 0.15, 0.15],
    "Store": [0.15, 0.30, 0.30, 0.25],
    "Mobile": [0.30, 0.35, 0.10, 0.25],
}
abandon_rate = {"Online": 0.25, "Store": 0.12, "Mobile": 0.40}
return_rate = {"Electronics": 0.20, "Clothing": 0.25, "Home": 0.08, "Sports": 0.10}
channel_draw = rng.choice(channels, size=n_sessions, p=[0.4, 0.35, 0.25])
category_draw = [rng.choice(categories, p=category_share[ch]) for ch in channel_draw]
outcome_draw = []
for ch, cat in zip(channel_draw, category_draw, strict=True):
    p_abandon = abandon_rate[ch]
    p_return = (1 - p_abandon) * return_rate[cat]
    outcome_draw.append(rng.choice(outcomes, p=[1 - p_abandon - p_return, p_return, p_abandon]))
df = pd.DataFrame({DIMENSIONS[0]: channel_draw, DIMENSIONS[1]: category_draw, DIMENSIONS[2]: outcome_draw})

# Plot: reads only df and the constants above
color_dim = DIMENSIONS[0]
n_total = len(df)
order = {dim: list(df[dim].value_counts().index) for dim in DIMENSIONS}
colors = {group: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, group in enumerate(order[color_dim])}
x_axis = np.linspace(BOX_HALF_WIDTH * 1.2, 1 - BOX_HALF_WIDTH * 1.2, len(DIMENSIONS))

# Segment geometry: height = share of observations, one common scale, each axis centered
max_cats = max(len(order[dim]) for dim in DIMENSIONS)
scale = (1 - SEGMENT_GAP * (max_cats - 1)) / n_total
seg_bottom = {}
seg_size = {}
for dim in DIMENSIONS:
    counts = df[dim].value_counts()
    used = counts.sum() * scale + SEGMENT_GAP * (len(counts) - 1)
    y = (1 - used) / 2
    for cat in order[dim]:
        seg_bottom[(dim, cat)] = y
        seg_size[(dim, cat)] = counts[cat] * scale
        y += counts[cat] * scale + SEGMENT_GAP

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.86, bottom=0.12)
ax.set_facecolor(PAGE_BG)

# Ribbons: one per (color group, left category, right category), stacked inside each segment
for i in range(len(DIMENSIONS) - 1):
    left, right = DIMENSIONS[i], DIMENSIONS[i + 1]
    keys = list(dict.fromkeys([color_dim, left, right]))
    flows = df.groupby(keys, sort=False).size().reset_index(name="count")
    flows["lcat"] = flows[left]
    flows["rcat"] = flows[right]
    flows["grp"] = flows[color_dim]
    flows["l"] = flows[left].map(order[left].index)
    flows["r"] = flows[right].map(order[right].index)
    flows["c"] = flows[color_dim].map(order[color_dim].index)
    left_cursor = dict(seg_bottom.items())
    right_cursor = dict(seg_bottom.items())
    left_y = {}
    right_y = {}
    for row in flows.sort_values(["l", "c", "r"]).itertuples():
        left_y[row.Index] = left_cursor[(left, row.lcat)]
        left_cursor[(left, row.lcat)] += row.count * scale
    for row in flows.sort_values(["r", "c", "l"]).itertuples():
        right_y[row.Index] = right_cursor[(right, row.rcat)]
        right_cursor[(right, row.rcat)] += row.count * scale
    x0 = x_axis[i] + BOX_HALF_WIDTH
    x1 = x_axis[i + 1] - BOX_HALF_WIDTH
    xa = x0 + (x1 - x0) * 0.4
    xb = x0 + (x1 - x0) * 0.6
    for row in flows.itertuples():
        h = row.count * scale
        yl, yr = left_y[row.Index], right_y[row.Index]
        vertices = [
            (x0, yl),
            (xa, yl),
            (xb, yr),
            (x1, yr),
            (x1, yr + h),
            (xb, yr + h),
            (xa, yl + h),
            (x0, yl + h),
            (x0, yl),
        ]
        codes = [Path.MOVETO] + [Path.CURVE4] * 3 + [Path.LINETO] + [Path.CURVE4] * 3 + [Path.CLOSEPOLY]
        color = colors[row.grp]
        ax.add_patch(
            mpatches.PathPatch(
                Path(vertices, codes), facecolor=color, edgecolor=color, linewidth=0.3, alpha=RIBBON_ALPHA
            )
        )

# Category segments with their labels
for i, dim in enumerate(DIMENSIONS):
    for cat in order[dim]:
        ax.add_patch(
            mpatches.Rectangle(
                (x_axis[i] - BOX_HALF_WIDTH, seg_bottom[(dim, cat)]),
                BOX_HALF_WIDTH * 2,
                seg_size[(dim, cat)],
                facecolor=ELEVATED_BG,
                edgecolor=INK_SOFT,
                linewidth=1.0,
                zorder=3,
            )
        )
        ax.text(
            x_axis[i],
            seg_bottom[(dim, cat)] + seg_size[(dim, cat)] / 2,
            cat,
            ha="center",
            va="center",
            fontsize=7,
            fontweight="bold",
            color=INK,
            zorder=4,
        )
    ax.text(x_axis[i], 1.02, dim, ha="center", va="bottom", fontsize=11, fontweight="bold", color=INK)

# Style
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.set_title(
    "parallel-categories-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", pad=26, color=INK
)

legend_patches = [mpatches.Patch(facecolor=colors[g], alpha=RIBBON_ALPHA, label=g) for g in order[color_dim]]
leg = ax.legend(
    handles=legend_patches,
    title=color_dim,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.02),
    ncol=len(legend_patches),
    fontsize=8,
    title_fontsize=9,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
plt.setp(leg.get_texts(), color=INK_SOFT)
plt.setp(leg.get_title(), color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
