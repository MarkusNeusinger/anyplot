"""anyplot.ai
radar-basic: Basic Radar Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.color": INK_SOFT,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
SCALE_MIN = 1  # the center of the radar: the lowest rating the scale allows
TESTERS = 40
AXES_DIAMETER = 0.683  # outermost ring as a share of the square canvas (about 1,640 px of 2,400)

# Columns: set these to your table's column names
ATTRIBUTE = "Attribute"  # role: category
SERIES = ["Daily trainer", "Race shoe"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("ratings.csv")
df = pd.DataFrame(
    {
        ATTRIBUTE: ["Cushioning", "Stability", "Grip", "Ventilation", "Lightness", "Durability"],
        SERIES[0]: [4.5, 3.9, 2.6, 2.2, 1.8, 4.0],
        SERIES[1]: [2.6, 3.3, 4.4, 4.1, 4.6, 2.7],
    }
)

# Plot: reads only df and the constants above
PRODUCT, SCORE, ANGLE = "Shoe", "Rating", "Angle"
categories = df[ATTRIBUTE].tolist()
n_vars = len(categories)
angles = np.linspace(0, 2 * np.pi, n_vars, endpoint=False)
long = df.melt(id_vars=ATTRIBUTE, value_vars=SERIES, var_name=PRODUCT, value_name=SCORE)
long[ANGLE] = np.tile(angles, len(SERIES))
# Join the last point back to the first within each product
closed = pd.concat(
    [pd.concat([g, g.head(1).assign(Angle=2 * np.pi)]) for _, g in long.groupby(PRODUCT, sort=False)], ignore_index=True
)
products = SERIES
colors = IMPRINT_PALETTE[: len(products)]

# Rings at regular steps from the scale minimum up to the first step past the data maximum
top = df[SERIES].max().max()
span = top - SCALE_MIN
step = next(m * 10**e for e in range(-3, 6) for m in (1, 2, 5) if m * 10**e >= span / 4)
scale_max = SCALE_MIN + np.ceil(span / step) * step
ring_values = SCALE_MIN + step * np.arange(1, round((scale_max - SCALE_MIN) / step) + 1)

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes(
    [0.5 - AXES_DIAMETER / 2, 0.505 - AXES_DIAMETER / 2, AXES_DIAMETER, AXES_DIAMETER], projection="polar"
)
ax.set_facecolor(PAGE_BG)
ax.set_theta_offset(np.pi / 2)
ax.set_theta_direction(-1)
ax.set_axisbelow(True)  # rings and spokes run behind outlines and dots

sns.lineplot(
    data=closed,
    x=ANGLE,
    y=SCORE,
    hue=PRODUCT,
    hue_order=products,
    palette=colors,
    sort=False,
    estimator=None,
    linewidth=3,
    marker="o",
    markersize=10,
    markeredgecolor=PAGE_BG,
    markeredgewidth=0.8,
    ax=ax,
)
for color, product in zip(colors, products, strict=True):
    group = closed[closed[PRODUCT] == product]
    ax.fill(group[ANGLE], group[SCORE], alpha=0.25, color=color, linewidth=0)

ax.set_xlabel("")  # the spokes carry their own labels
ax.set_ylabel("")  # the ring values are labeled on the rings
ax.set_xticks(angles, categories, fontsize=13, color=INK, fontweight="medium")
ax.tick_params(axis="x", pad=14)
ax.set_ylim(SCALE_MIN, scale_max)
ax.set_yticks(ring_values, [])
ax.grid(True, alpha=0.25 if THEME == "light" else 0.30, linestyle="-", linewidth=1, color=INK_SOFT)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_alpha(0.4)

# Ring values sit just outside their ring in the gap between the first two spokes
gap_angle = angles[1] / 2
for value in ring_values:
    ax.text(
        gap_angle,
        value,
        f"{value:g}",
        fontsize=11,
        color=INK_SOFT,
        ha="left",
        va="bottom",
        zorder=6,
        bbox={"facecolor": PAGE_BG, "alpha": 0.75, "edgecolor": "none", "pad": 1.0},
    )

sns.move_legend(
    ax,
    "lower center",
    bbox_to_anchor=(0.5, 0.005),
    bbox_transform=fig.transFigure,
    ncol=len(products),
    title=None,
    fontsize=12,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
for text in ax.get_legend().get_texts():
    text.set_color(INK)

fig.text(
    0.5,
    0.99,
    "radar-basic · python · seaborn · anyplot.ai",
    ha="center",
    va="top",
    fontsize=14,
    fontweight="medium",
    color=INK,
)
fig.text(
    0.5,
    0.955,
    f"Two running shoes, mean rating by {TESTERS} testers from {SCALE_MIN:g} (bad) to {ring_values[-1]:g} (good)",
    ha="center",
    va="top",
    fontsize=11,
    color=INK_SOFT,
)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
