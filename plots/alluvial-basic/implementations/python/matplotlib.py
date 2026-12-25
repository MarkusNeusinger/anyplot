""" anyplot.ai
alluvial-basic: Basic Alluvial Diagram
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-25
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.path import Path


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


def luminance(hex_color):
    """Relative luminance of a #RRGGBB color."""
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(c1, c2):
    hi, lo = sorted((luminance(c1), luminance(c2)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# Columns: set these to your table's column names
TIME_POINT = "Time point"  # role: time_point
NEXT_TIME_POINT = "Next time point"  # role: extra
CATEGORY = "Main format"  # role: category
NEXT_CATEGORY = "Main format at next time point"  # role: extra
VALUE = "Listeners (count)"  # role: value
FLOW = "Flow (listeners)"  # role: flow

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# Invented panel of 1,000 music listeners by the format they use most: one row per band,
# from (year, format) to (next year, format). Row sums are the block sizes, column sums the next ones.
parties = ["Radio", "CDs", "Downloads", "Streaming"]
years = ["2012", "2015", "2018", "2021"]
flow_matrices = [
    [[200, 20, 20, 60], [40, 190, 30, 80], [15, 25, 170, 30], [5, 15, 20, 80]],
    [[170, 10, 10, 70], [20, 140, 10, 80], [15, 10, 110, 105], [15, 20, 50, 165]],
    [[140, 5, 5, 70], [10, 100, 5, 65], [10, 5, 100, 65], [10, 20, 30, 360]],
]
df = pd.DataFrame(
    [
        {
            TIME_POINT: years[k],
            NEXT_TIME_POINT: years[k + 1],
            CATEGORY: src,
            NEXT_CATEGORY: dst,
            VALUE: sum(matrix[i]),
            FLOW: matrix[i][j],
        }
        for k, matrix in enumerate(flow_matrices)
        for i, src in enumerate(parties)
        for j, dst in enumerate(parties)
    ]
)

# Plot: reads only df and the constants above
time_points = list(dict.fromkeys([*df[TIME_POINT], *df[NEXT_TIME_POINT]]))
categories = list(dict.fromkeys([*df[CATEGORY], *df[NEXT_CATEGORY]]))
colors = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}

# Block value per (time point, category): outflow, or inflow in the last column
out_sum = df.groupby([TIME_POINT, CATEGORY])[VALUE].first()
in_sum = df.groupby([NEXT_TIME_POINT, NEXT_CATEGORY])[FLOW].sum()
node_values = {
    (tp, cat): (out_sum if (tp, cat) in out_sum.index else in_sum).get((tp, cat), 0.0)
    for tp in time_points
    for cat in categories
}

# Layout: stacked blocks per column, heights proportional to value
x_positions = {tp: 2.0 + 2.0 * i for i, tp in enumerate(time_points)}
node_width = 0.9
total_height = 7.5
node_gap = 0.2
usable_height = total_height - (len(categories) - 1) * node_gap

node_bounds = {}
for tp in time_points:
    column_total = sum(node_values[(tp, cat)] for cat in categories)
    y = 0.5
    for cat in categories:
        height = node_values[(tp, cat)] / column_total * usable_height
        node_bounds[(tp, cat)] = (y, height)
        y += height + node_gap

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Bands between neighboring columns: width proportional to flow, bezier edges
from_offsets = dict.fromkeys(node_bounds, 0.0)
to_offsets = dict.fromkeys(node_bounds, 0.0)
for _, row in df.iterrows():
    tp_from, tp_to, cat_from, cat_to, flow = (
        row[TIME_POINT],
        row[NEXT_TIME_POINT],
        row[CATEGORY],
        row[NEXT_CATEGORY],
        row[FLOW],
    )
    from_total = sum(node_values[(tp_from, c)] for c in categories)
    to_total = sum(node_values[(tp_to, c)] for c in categories)
    from_height = flow / from_total * usable_height
    to_height = flow / to_total * usable_height

    x0 = x_positions[tp_from] + node_width / 2
    x1 = x_positions[tp_to] - node_width / 2
    mid_x = (x0 + x1) / 2

    y0_start = node_bounds[(tp_from, cat_from)][0] + from_offsets[(tp_from, cat_from)]
    y0_end = y0_start + from_height
    y1_start = node_bounds[(tp_to, cat_to)][0] + to_offsets[(tp_to, cat_to)]
    y1_end = y1_start + to_height

    verts = [
        (x0, y0_start),
        (mid_x, y0_start),
        (mid_x, y1_start),
        (x1, y1_start),
        (x1, y1_end),
        (mid_x, y1_end),
        (mid_x, y0_end),
        (x0, y0_end),
        (x0, y0_start),
    ]
    codes = [
        Path.MOVETO,
        Path.CURVE4,
        Path.CURVE4,
        Path.CURVE4,
        Path.LINETO,
        Path.CURVE4,
        Path.CURVE4,
        Path.CURVE4,
        Path.CLOSEPOLY,
    ]
    ax.add_patch(mpatches.PathPatch(Path(verts, codes), facecolor=colors[cat_from], edgecolor="none", alpha=0.4))

    from_offsets[(tp_from, cat_from)] += from_height
    to_offsets[(tp_to, cat_to)] += to_height

# Blocks with category and value labels
for (tp, cat), (y_start, height) in node_bounds.items():
    x = x_positions[tp]
    ax.add_patch(
        mpatches.Rectangle(
            (x - node_width / 2, y_start), node_width, height, facecolor=colors[cat], edgecolor=INK_SOFT, linewidth=0.8
        )
    )
    ax.text(
        x,
        y_start + height / 2,
        f"{cat}\n{node_values[(tp, cat)]:g}",
        ha="center",
        va="center",
        fontsize=7.5,
        fontweight="bold",
        linespacing=1.15,
        color=max(("#1A1A17", "#F0EFE8"), key=lambda ink: contrast(ink, colors[cat])),
    )

# Column headers
for tp in time_points:
    ax.text(
        x_positions[tp], total_height + 0.8, tp, ha="center", va="bottom", fontsize=12, fontweight="bold", color=INK
    )

# Legend
legend_handles = [mpatches.Patch(color=colors[cat], label=cat) for cat in categories]
leg = ax.legend(
    handles=legend_handles,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.0),
    ncol=len(categories),
    fontsize=8,
    framealpha=0.95,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.8)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Style
x_values = list(x_positions.values())
ax.set_xlim(min(x_values) - 1.2, max(x_values) + 1.2)
ax.set_ylim(-1.0, total_height + 1.5)
title = f"{sum(node_values[(time_points[0], cat)] for cat in categories):,.0f} Music Listeners by Main Format · alluvial-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)
ax.axis("off")

fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.02)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
