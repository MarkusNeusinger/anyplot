""" anyplot.ai
scatter-annotated: Annotated Scatter Plot with Text Labels
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.text import Text
from matplotlib.transforms import Bbox


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is always the first series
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
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
GDP = "GDP per capita (thousand USD)"  # role: x
LIFE_EXPECTANCY = "Life expectancy (years)"  # role: y
COUNTRY = "Country"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("countries.csv")
df = pd.DataFrame(
    {
        COUNTRY: [
            "Norway",
            "United States",
            "Germany",
            "Australia",
            "Japan",
            "Saudi Arabia",
            "Turkey",
            "China",
            "Russia",
            "Brazil",
            "Mexico",
            "South Africa",
            "Indonesia",
            "India",
            "Nigeria",
            "Rwanda",
        ],
        GDP: [82.0, 76.3, 51.4, 64.8, 34.0, 30.4, 12.8, 12.7, 12.2, 8.9, 11.1, 6.7, 4.8, 2.4, 2.2, 0.9],
        LIFE_EXPECTANCY: [
            83.2,
            78.5,
            81.0,
            83.3,
            84.5,
            77.6,
            76.0,
            78.2,
            73.2,
            75.5,
            75.1,
            64.4,
            68.0,
            70.2,
            53.6,
            69.0,
        ],
    }
)

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

sns.scatterplot(
    data=df,
    x=GDP,
    y=LIFE_EXPECTANCY,
    s=110,
    alpha=0.7,
    color=IMPRINT_PALETTE[0],
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
)
ax.set_xscale("log")
ax.margins(x=0.12, y=0.16)

# Style
title = "scatter-annotated · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(GDP, fontsize=10)
ax.set_ylabel(LIFE_EXPECTANCY, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.set_xticks([1, 3, 10, 30, 100], ["1", "3", "10", "30", "100"])
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6)
sns.despine(ax=ax)
plt.tight_layout()

# Each label tries 8 directions at 3 distances around its marker and keeps the one with the lowest
# cost: overlap with markers, earlier labels, leader lines of other labels and the axes edge.
# Only text moves, markers stay at their values. Labels are placed most-crowded point first.
LABEL_SIZE = 8
GAP = 7  # distance between marker center and label anchor, in points
DIRECTIONS = [  # (unit dx, unit dy, ha, va), in order of preference
    (1, 0, "left", "center"),
    (-1, 0, "right", "center"),
    (0, -1, "center", "top"),
    (0, 1, "center", "bottom"),
    (1, 1, "left", "bottom"),
    (-1, 1, "right", "bottom"),
    (1, -1, "left", "top"),
    (-1, -1, "right", "top"),
]
DISTANCES = [1, 2, 3]
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
pt = fig.dpi / 72  # pixels per point
marker_r = 7 * pt  # marker radius plus air, in pixels
centers = ax.transData.transform(df[[GDP, LIFE_EXPECTANCY]].to_numpy())
axes_box = ax.get_window_extent()
crowding = ((np.linalg.norm(centers[:, None] - centers[None], axis=2) < 60 * pt).sum(axis=1)).tolist()


def overlap(a, b):
    box = Bbox.intersection(a, b)
    return box.width * box.height if box else 0.0


def seg_dist(p, a, b):
    t = np.clip(np.dot(p - a, b - a) / max(np.dot(b - a, b - a), 1e-9), 0, 1)
    return np.linalg.norm(p - (a + t * (b - a)))


placed = []  # (text box, leader start, leader end, index)
choice = {}
for i in sorted(range(len(df)), key=lambda k: -crowding[k]):
    best = None
    for dist_rank, dist in enumerate(DISTANCES):
        for dir_rank, (ux, uy, ha, va) in enumerate(DIRECTIONS):
            dx, dy = ux * GAP * dist, uy * GAP * dist
            probe = ax.text(0, 0, df.loc[i, COUNTRY], fontsize=LABEL_SIZE, ha=ha, va=va)
            w, h = Text.get_window_extent(probe, renderer).size
            probe.remove()
            ax_px, ay_px = centers[i] + np.array([dx, dy]) * pt
            x0 = ax_px - {"left": 0, "center": w / 2, "right": w}[ha]
            y0 = ay_px - {"bottom": 0, "center": h / 2, "top": h}[va]
            box = Bbox.from_bounds(x0, y0, w, h)
            pad = Bbox.from_bounds(x0 - 2 * pt, y0 - 2 * pt, w + 4 * pt, h + 4 * pt)
            cost = dist_rank * 1.0 + dir_rank * 0.05
            cost += sum(overlap(pad, o[0]) for o in placed) * 1e-2
            cost += (
                sum(
                    overlap(pad, Bbox.from_bounds(cx - marker_r, cy - marker_r, 2 * marker_r, 2 * marker_r))
                    for cx, cy in centers
                )
                * 1e-2
            )
            cost += (w * h - overlap(box, axes_box)) * 1e-1
            start, end = centers[i], np.array([ax_px, ay_px])
            for j, (cx, cy) in enumerate(centers):
                if j != i and seg_dist(np.array([cx, cy]), start, end) < marker_r:
                    cost += 50
            for o in placed:  # a leader line running through an earlier label
                if any(
                    overlap(o[0], Bbox.from_bounds(*(start + (end - start) * f - 2), 4, 4)) for f in (0.3, 0.6, 0.9)
                ):
                    cost += 50
            if best is None or cost < best[0]:
                best = (cost, (dx, dy, ha, va), box, start, end)
    choice[i] = best[1]
    placed.append((best[2], best[3], best[4], i))

for i, (dx, dy, ha, va) in choice.items():
    ax.annotate(
        df.loc[i, COUNTRY],
        xy=(df.loc[i, GDP], df.loc[i, LIFE_EXPECTANCY]),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=LABEL_SIZE,
        color=INK_SOFT,
        ha=ha,
        va=va,
        arrowprops={"arrowstyle": "-", "color": INK_SOFT, "alpha": 0.6, "lw": 0.6, "shrinkA": 1, "shrinkB": 5},
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
