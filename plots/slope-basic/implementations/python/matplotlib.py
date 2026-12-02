"""anyplot.ai
slope-basic: Basic Slope Chart (Slopegraph)
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.transforms import blended_transform_factory


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

COLOR_INC = "#009E73"  # Imprint green — profit/gain semantic anchor
COLOR_DEC = "#AE3030"  # Imprint matte red — loss/decrease semantic anchor

# Columns: set these to your table's column names
ENTITY = "Product"  # role: entity
START = "Q1 2024"  # role: value_start
END = "Q4 2024"  # role: value_end

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
# Quarterly revenue ($M) for a consumer-electronics product line
df = pd.DataFrame(
    {
        ENTITY: [
            "Power Bank",
            "Bluetooth Speaker",
            "Fitness Tracker",
            "Thermostat",
            "Robot Vacuum",
            "ANC Headphones",
            "Action Camera",
            "Video Doorbell",
        ],
        START: [4.2, 7.1, 9.4, 12.8, 14.3, 19.6, 22.5, 26.9],
        END: [6.8, 5.3, 12.1, 15.9, 11.6, 18.2, 27.4, 23.1],
    }
)

# Plot
LABEL_GAP = 0.072  # minimum label spacing as a share of the value span


def spread_labels(values, gap):
    """Label positions: sorted by value, pushed up where neighbours are closer than gap."""
    positions = pd.Series(index=values.index, dtype=float)
    previous = None
    for idx in values.sort_values().index:
        positions[idx] = values[idx] if previous is None else max(values[idx], positions[previous] + gap)
        previous = idx
    return positions


span = df[[START, END]].max().max() - df[[START, END]].min().min()
start_label_pos = spread_labels(df[START], LABEL_GAP * span)
end_label_pos = spread_labels(df[END], LABEL_GAP * span)

# Canvas: landscape canvas: figsize x dpi = 3200x1800px, no bbox_inches="tight"
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.29, right=0.71, top=0.83, bottom=0.14)

x_positions = [0, 1]

# Vertical column lines at axis positions — structural anchors for the slopegraph
for x in x_positions:
    ax.axvline(x, color=INK_SOFT, linewidth=0.8, alpha=0.2, zorder=0)

# Blended transform (axes-fraction x, data y): labels sit a fixed fraction of the
# axes width outside the plotted columns regardless of the data's y-range, so the
# collision-nudge math above only ever needs to reason in data (y) space.
label_transform = blended_transform_factory(ax.transAxes, ax.transData)
label_stroke = [patheffects.withStroke(linewidth=2, foreground=PAGE_BG)]

for i, row in df.iterrows():
    product, q1, q4 = row[ENTITY], row[START], row[END]
    color = COLOR_INC if q4 >= q1 else COLOR_DEC
    ax.plot(
        x_positions,
        [q1, q4],
        marker="o",
        markersize=8,
        linewidth=2.5,
        color=color,
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.2,
    )

    # Left label: product name + Q1 value; dotted stub if the label was nudged to avoid a collision
    lpos = start_label_pos[i]
    if abs(lpos - q1) > 0.05:
        ax.plot(
            [-0.09, -0.09], [q1, lpos], color=color, linewidth=0.7, alpha=0.4, linestyle=":", transform=label_transform
        )
    ax.text(
        -0.16,
        lpos,
        f"{product}: ${q1:.1f}M",
        ha="right",
        va="center",
        fontsize=8,
        color=color,
        fontweight="bold",
        transform=label_transform,
        clip_on=False,
        path_effects=label_stroke,
    )

    # Right label: product name + Q4 value; dotted stub if the label was nudged to avoid a collision
    rpos = end_label_pos[i]
    if abs(rpos - q4) > 0.05:
        ax.plot(
            [1.09, 1.09], [q4, rpos], color=color, linewidth=0.7, alpha=0.4, linestyle=":", transform=label_transform
        )
    ax.text(
        1.16,
        rpos,
        f"{product}: ${q4:.1f}M",
        ha="left",
        va="center",
        fontsize=8,
        color=color,
        fontweight="bold",
        transform=label_transform,
        clip_on=False,
        path_effects=label_stroke,
    )

# Style
ax.set_xlim(-0.05, 1.05)
ax.set_xticks(x_positions)
ax.set_xticklabels([START, END], fontsize=10, fontweight="bold", color=INK)

title = "slope-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)

ax.set_ylabel("Quarterly revenue ($M)", fontsize=10, color=INK)
ax.yaxis.set_label_coords(-0.64, 0.5)
ax.tick_params(axis="x", length=0)
ax.tick_params(axis="y", labelsize=8, labelcolor=INK_SOFT, colors=INK_SOFT)

# FuncFormatter for y-axis: show units inline as "$XM" for self-documenting tick labels
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda val, _: f"${val:.0f}M"))

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["bottom"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)

ax.grid(True, axis="y", alpha=0.15, linewidth=0.8, color=INK)

# Legend below the column labels
legend_elements = [
    Line2D(
        [0], [0], color=COLOR_INC, linewidth=2.5, marker="o", markersize=7, markeredgecolor=PAGE_BG, label="Increase"
    ),
    Line2D(
        [0], [0], color=COLOR_DEC, linewidth=2.5, marker="o", markersize=7, markeredgecolor=PAGE_BG, label="Decrease"
    ),
]
leg = ax.legend(
    handles=legend_elements, loc="upper center", bbox_to_anchor=(0.5, -0.07), fontsize=8, frameon=True, ncol=2
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
