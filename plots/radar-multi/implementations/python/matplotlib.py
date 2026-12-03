"""anyplot.ai
radar-multi: Multi-Series Radar Chart
Library: matplotlib 3.11.1 | Python 3.13.15
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "h"]

# Columns: set these to your table's column names
ATTRIBUTE = "Attribute"  # role: category
SCORE = "Score (0-100)"  # role: value
PRODUCT = "Product"  # role: series

# Data: product comparison across key attributes — replace with your own long table,
# for example df = pd.read_csv("scores.csv")
_attributes = ["Performance", "Battery Life", "Camera", "Display", "Build Quality", "Value"]
_scores = {
    "Product A": [85, 70, 90, 88, 75, 65],
    "Product B": [72, 95, 78, 82, 88, 80],
    "Product C": [90, 60, 85, 75, 70, 90],
}
df = pd.DataFrame(
    {
        PRODUCT: [p for p in _scores for _ in _attributes],
        ATTRIBUTE: _attributes * len(_scores),
        SCORE: [v for vals in _scores.values() for v in vals],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=ATTRIBUTE, columns=PRODUCT, values=SCORE, sort=False)
categories = list(table.index)
n_categories = len(categories)
leader = table.mean().idxmax()  # highest average score gets visual emphasis

# Angle for each axis, closed back to the first
angles = np.linspace(0, 2 * np.pi, n_categories, endpoint=False).tolist()
angles += angles[:1]

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"polar": True}, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# First category at the top, going clockwise
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)

# The leader draws bolder and on top, guiding the eye without a text annotation
for idx, product in enumerate(table.columns):
    is_leader = product == leader
    values_closed = table[product].tolist()
    values_closed += values_closed[:1]
    z = 1.5 if is_leader else 1
    ax.plot(
        angles,
        values_closed,
        marker=MARKERS[idx],
        linestyle="-",
        linewidth=3.5 if is_leader else 2.5,
        label=product,
        color=IMPRINT_PALETTE[idx],
        markersize=12 if is_leader else 8,
        markeredgecolor=PAGE_BG,
        markeredgewidth=1,
        zorder=z,
    )
    ax.fill(angles, values_closed, alpha=0.35 if is_leader else 0.18, color=IMPRINT_PALETTE[idx], zorder=z)

# Set category labels at each axis, nudged outward and aligned by their
# rendered screen position (accounting for the N-zero/clockwise rotation
# above) so labels on the right lean left, labels on the left lean right,
# and top/bottom labels stay centered — none collide with their own markers
ax.set_xticks(angles[:-1])
tick_labels = ax.set_xticklabels(categories, fontsize=13, fontweight="bold", color=INK)
ax.tick_params(axis="x", pad=14)
for label, raw_angle in zip(tick_labels, angles[:-1], strict=True):
    cos_disp = np.cos(np.pi / 2 - raw_angle)
    if cos_disp > 0.3:
        label.set_horizontalalignment("left")
    elif cos_disp < -0.3:
        label.set_horizontalalignment("right")
    else:
        label.set_horizontalalignment("center")

# Set radial grid — fewer labels (25/50/75/100) placed in the empty sector
# between Display and Build Quality, away from every category axis, so they
# no longer collide with each other or with the data. Labels keep an opaque
# halo so they stay legible where polygon fills cross the radial axis
ax.set_ylim(0, 100)
ax.set_yticks([25, 50, 75, 100])
r_tick_labels = ax.set_yticklabels(["25", "50", "75", "100"], fontsize=13, color=INK_SOFT)
# set_rlabel_position takes a RAW (pre-rotation) angle; raw=210 (Build
# Quality's own axis) renders at display angle 240 = between Display (270)
# and Build Quality (210) after the theta_zero_location/direction rotation
ax.set_rlabel_position(210)
for label in r_tick_labels:
    label.set_bbox({"facecolor": PAGE_BG, "edgecolor": "none", "alpha": 0.9, "pad": 1.5})

# Grid styling
ax.yaxis.grid(True, linestyle="-", alpha=0.15, linewidth=0.8, color=INK_SOFT)
ax.xaxis.grid(True, linestyle="-", alpha=0.15, linewidth=0.8, color=INK_SOFT)

# Title — figure-level (not axes-level) so it stays centered on the full
# canvas regardless of how the legend reshapes the polar axes below
fig.suptitle("radar-multi · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.97)

# Legend outside the circular grid, vertically centered — leader label
# rendered bold to echo its bolder polygon
leg = ax.legend(
    title=PRODUCT,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.03),
    bbox_transform=fig.transFigure,
    ncol=len(table.columns),
    fontsize=13,
    title_fontsize=13,
    framealpha=1.0,
)
leg.get_title().set_color(INK)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.8)
for text in leg.get_texts():
    text.set_color(INK)
    if text.get_text() == leader:
        text.set_fontweight("bold")

# Explicit margins (not tight_layout) so the polar axes sit vertically
# centered in the square canvas — top/bottom margins balanced, right margin
# reserved for the legend
fig.subplots_adjust(left=0.25, right=0.75, top=0.82, bottom=0.18)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
