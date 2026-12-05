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

# Imprint palette: all eight positions, one per color group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names, in axis order
DIMENSIONS = ["Channel", "Category", "Outcome"]  # role: dimension_

# Data: replace this block with your own table, for example df = pd.read_csv("sessions.csv")
rng = np.random.default_rng(42)
channel_levels = ["Online", "Store", "Mobile"]
category_levels = ["Electronics", "Clothing", "Home", "Sports"]
outcome_levels = ["Purchased", "Returned", "Abandoned"]
n_sessions = 500

channels = rng.choice(channel_levels, size=n_sessions, p=[0.4, 0.35, 0.25])
category_share = {
    "Online": [0.42, 0.22, 0.18, 0.18],
    "Store": [0.15, 0.35, 0.35, 0.15],
    "Mobile": [0.30, 0.20, 0.10, 0.40],
}
categories = np.array([rng.choice(category_levels, p=category_share[ch]) for ch in channels])
outcome_share = {
    "Electronics": [0.55, 0.25, 0.20],
    "Clothing": [0.55, 0.15, 0.30],
    "Home": [0.75, 0.05, 0.20],
    "Sports": [0.60, 0.10, 0.30],
}
outcomes = np.array([rng.choice(outcome_levels, p=outcome_share[cat]) for cat in categories])
df = pd.DataFrame(
    {
        DIMENSIONS[0]: pd.Categorical(channels, categories=channel_levels),
        DIMENSIONS[1]: pd.Categorical(categories, categories=category_levels),
        DIMENSIONS[2]: pd.Categorical(outcomes, categories=outcome_levels),
    }
)

# Plot: reads only df and the constants above
dimensions = list(DIMENSIONS)
CHANNEL = dimensions[0]  # colors follow the first dimension
levels = {dim: list(df[dim].astype("category").cat.categories) for dim in dimensions}
rank = {dim: {cat: i for i, cat in enumerate(levels[dim])} for dim in dimensions}
channel_color = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(levels[CHANNEL])}

# Vertical layout: one global scale so ribbon widths match segment lengths on every axis
gap = 0.025
top_y, usable = 0.92, 0.84
max_gaps = gap * (max(len(levels[d]) for d in dimensions) - 1)
scale = (usable - max_gaps) / len(df)
x_pos = np.linspace(0.1, 0.9, len(dimensions))
half_w = 0.065

seg_top = {}
for dim in dimensions:
    counts = df[dim].value_counts()
    total_h = counts.sum() * scale + gap * (len(levels[dim]) - 1)
    cursor = top_y - (usable - total_h) / 2
    seg_top[dim] = {}
    for cat in levels[dim]:
        seg_top[dim][cat] = cursor
        cursor -= counts[cat] * scale + gap

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.9, bottom=0.12)

# Ribbons: one per (channel, left category, right category), colored by channel across every gap
for i in range(len(dimensions) - 1):
    d1, d2 = dimensions[i], dimensions[i + 1]
    keys = list(dict.fromkeys([CHANNEL, d1, d2]))
    flows = df.groupby(keys, observed=True).size().reset_index(name="n")
    flows["r1"] = flows[d1].map(rank[d1])
    flows["r2"] = flows[d2].map(rank[d2])
    flows["rc"] = flows[CHANNEL].map(rank[CHANNEL])
    flows["color"] = flows[CHANNEL].map(channel_color)
    left = flows.sort_values(["r1", "r2", "rc"])
    left_offset = left.groupby(d1, observed=True)["n"].cumsum() - left["n"]
    flows["left_top"] = left[d1].map(seg_top[d1]).astype(float) - left_offset * scale
    right = flows.sort_values(["r2", "r1", "rc"])
    right_offset = right.groupby(d2, observed=True)["n"].cumsum() - right["n"]
    flows["right_top"] = right[d2].map(seg_top[d2]).astype(float) - right_offset * scale
    xa, xb = x_pos[i] + half_w, x_pos[i + 1] - half_w
    xm1, xm2 = xa + (xb - xa) * 0.4, xa + (xb - xa) * 0.6
    for row in flows.itertuples(index=False):
        h = row.n * scale
        lt, rt = row.left_top, row.right_top
        vertices = [
            (xa, lt),
            (xm1, lt),
            (xm2, rt),
            (xb, rt),
            (xb, rt - h),
            (xm2, rt - h),
            (xm1, lt - h),
            (xa, lt - h),
            (xa, lt),
        ]
        codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
        ax.add_patch(
            mpatches.PathPatch(
                Path(vertices, [*codes, Path.CLOSEPOLY]),
                facecolor=row.color,
                edgecolor=PAGE_BG,
                linewidth=0.3,
                alpha=0.65,
            )
        )

# Category segments with labels, and the dimension names above each axis
counts_by_dim = {dim: df[dim].value_counts() for dim in dimensions}
for x, dim in zip(x_pos, dimensions, strict=True):
    for cat in levels[dim]:
        h = counts_by_dim[dim][cat] * scale
        ax.add_patch(
            mpatches.Rectangle(
                (x - half_w, seg_top[dim][cat] - h),
                2 * half_w,
                h,
                facecolor=ELEVATED_BG,
                edgecolor=INK_SOFT,
                linewidth=1.2,
            )
        )
        ax.text(x, seg_top[dim][cat] - h / 2, cat, ha="center", va="center", fontsize=8, fontweight="bold", color=INK)
    ax.text(x, top_y + 0.035, dim, ha="center", va="bottom", fontsize=11, fontweight="bold", color=INK)

ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

title = "parallel-categories-basic · python · matplotlib · anyplot.ai"
fig.suptitle(title, fontsize=13, fontweight="medium", color=INK, y=0.96)

legend_patches = [mpatches.Patch(facecolor=channel_color[ch], alpha=0.65, label=ch) for ch in levels[CHANNEL]]
leg = fig.legend(
    handles=legend_patches,
    title=CHANNEL,
    loc="lower center",
    ncol=len(legend_patches),
    fontsize=9,
    title_fontsize=10,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    bbox_to_anchor=(0.5, 0.01),
)
leg.get_title().set_color(INK)
plt.setp(leg.get_texts(), color=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
