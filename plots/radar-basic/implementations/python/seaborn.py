""" anyplot.ai
radar-basic: Basic Radar Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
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
GRID_STEP = 20  # radial gridlines every 20 points on the 0-100 scale
SCALE_MAX = 100

# Columns: set these to your table's column names
ATTRIBUTE = "Attribute"  # role: category
SERIES = ["Budget Model", "Premium Model"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        ATTRIBUTE: ["Price", "Quality", "Durability", "Usability", "Design", "Warranty"],
        SERIES[0]: [90, 60, 65, 75, 55, 60],
        SERIES[1]: [45, 92, 85, 80, 90, 88],
    }
)

# Plot: reads only df and the constants above
PRODUCT, SCORE, ANGLE = "Product", "Score", "Angle"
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

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(projection="polar")
ax.set_facecolor(PAGE_BG)
ax.set_theta_offset(np.pi / 2)
ax.set_theta_direction(-1)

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
ax.set_axisbelow(False)  # radial value labels are drawn above the polygon edges
ax.set_xticks(angles, categories, fontsize=13, color=INK, fontweight="medium")
ax.tick_params(axis="x", pad=14)
ax.set_ylim(0, SCALE_MAX)
ring_values = np.arange(GRID_STEP, SCALE_MAX + 1, GRID_STEP)
ax.set_yticks(ring_values, [str(v) for v in ring_values], fontsize=10, color=INK_SOFT)
ax.set_rlabel_position(180 / n_vars)  # radial values sit in the gap between two spokes
for label in ax.get_yticklabels():
    label.set_bbox({"facecolor": PAGE_BG, "alpha": 0.75, "edgecolor": "none", "pad": 1.5})

ax.grid(True, alpha=0.25 if THEME == "light" else 0.30, linestyle="-", linewidth=1, color=INK_SOFT)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_alpha(0.4)

sns.move_legend(
    ax,
    "upper right",
    bbox_to_anchor=(1.22, 1.24),
    fontsize=11,
    title_fontsize=11,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
legend = ax.get_legend()
for text in legend.get_texts():
    text.set_color(INK)
legend.get_title().set_color(INK)

ax.set_title("radar-basic · python · seaborn · anyplot.ai", fontsize=14, fontweight="medium", color=INK, pad=34)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
