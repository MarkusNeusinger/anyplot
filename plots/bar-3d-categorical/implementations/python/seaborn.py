""" anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 78/100 | Updated: 2027-01-02
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_hex, to_rgb
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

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
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Column constants
PRODUCT = "Product Category"  # role: x_category
REGION = "Region"  # role: y_category
UNITS = "Units Sold (thousands)"  # role: value

# Data: quarterly unit sales (thousands) by product category and region
np.random.seed(42)
_products = ["Laptops", "Tablets", "Phones", "Monitors"]
_regions = ["North", "South", "East", "West"]
_base = np.array(
    [[45.2, 31.8, 38.5, 27.9], [22.1, 18.4, 25.3, 20.1], [68.7, 55.2, 72.1, 60.8], [15.3, 11.9, 18.2, 13.7]]
)
_sales = _base + np.random.normal(0, 1.2, _base.shape)
df = pd.DataFrame(
    {PRODUCT: np.repeat(_products, len(_regions)), REGION: np.tile(_regions, len(_products)), UNITS: _sales.ravel()}
)

# Plot
# Product colors follow the order of first appearance; the product axis is
# ordered by its tallest bar so the tallest row stands at the back of the view.
regions = list(dict.fromkeys(df[REGION]))
colors = {p: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, p in enumerate(dict.fromkeys(df[PRODUCT]))}
products = list(df.groupby(PRODUCT)[UNITS].max().sort_values(ascending=False).index)
top = df[UNITS].max()
INK_DARK, INK_LIGHT = "#1A1A17", "#FAF8F1"


def luminance(hex_color):
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def label_color(hex_color):
    lum = luminance(hex_color)
    return (
        INK_DARK
        if (lum + 0.05) / (luminance(INK_DARK) + 0.05) >= (luminance(INK_LIGHT) + 0.05) / (lum + 0.05)
        else INK_LIGHT
    )


fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(111, projection="3d")

bar_w = 0.7
for row in df.itertuples(index=False):
    x0 = products.index(row[0]) - bar_w / 2
    y0 = regions.index(row[1]) - bar_w / 2
    x1, y1, h = x0 + bar_w, y0 + bar_w, row[2]
    lid = colors[row[0]]
    side = to_hex(np.array(to_rgb(lid)) * 0.72)
    faces = [
        [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)],
        [(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)],
        [(x0, y0, 0), (x1, y0, 0), (x1, y0, h), (x0, y0, h)],
        [(x0, y1, 0), (x1, y1, 0), (x1, y1, h), (x0, y1, h)],
        [(x0, y0, 0), (x0, y1, 0), (x0, y1, h), (x0, y0, h)],
        [(x1, y0, 0), (x1, y1, 0), (x1, y1, h), (x1, y0, h)],
    ]
    ax.add_collection3d(
        Poly3DCollection(faces, facecolors=[side, lid, side, side, side, side], edgecolors=PAGE_BG, linewidths=0.6)
    )
    ax.text(
        x0 + bar_w / 2,
        y0 + bar_w / 2,
        h,
        f"{h:.0f}",
        ha="center",
        va="center",
        fontsize=9,
        color=label_color(lid),
        fontweight="bold",
        zorder=1000,
    )

ax.set_xticks(range(len(products)))
ax.set_xticklabels(products, fontsize=8)
ax.set_yticks(range(len(regions)))
ax.set_yticklabels(regions, fontsize=8)
ax.tick_params(axis="x", colors=INK_SOFT, pad=2)
ax.tick_params(axis="y", colors=INK_SOFT, pad=2)
ax.tick_params(axis="z", labelsize=8, colors=INK_SOFT)
ax.set_zlim(0, top * 1.1)

ax.set_xlabel(PRODUCT, fontsize=10, color=INK, labelpad=22)
ax.set_ylabel(REGION, fontsize=10, color=INK, labelpad=2)
ax.set_zlabel(UNITS, fontsize=10, color=INK, labelpad=6)
ax.set_title("bar-3d-categorical · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=4)

ax.view_init(elev=35, azim=20)
ax.set_box_aspect((1, 1, 0.75), zoom=1.0)

# Base-plane and wall grid lines, subtle; panes transparent
ax.grid(True)
for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.pane.fill = False
    axis.pane.set_edgecolor(INK_SOFT)
    axis.pane.set_alpha(0.25)
    axis._axinfo["grid"].update(color=INK, alpha=0.18, linewidth=0.6)

patches = [mpatches.Patch(color=colors[p], label=p) for p in products]
fig.subplots_adjust(left=0.02, right=0.86, top=0.93, bottom=0.09)
legend = fig.legend(
    handles=patches,
    loc="center right",
    bbox_to_anchor=(0.985, 0.5),
    fontsize=8,
    title=PRODUCT,
    title_fontsize=9,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK_SOFT,
)
legend.get_title().set_color(INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
