""" anyplot.ai
venn-basic: Venn Diagram
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.optimize import brentq


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per set in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "axes.labelcolor": INK, "text.color": INK},
)

# Constants
MAX_SETS = 3  # a Venn diagram stays readable with at most three circles

# Columns: set these to your table's column names; each set column is named after its set
SET_A = "AWS"  # role: set_a
SET_B = "Google Cloud"  # role: set_b
SET_C = "Azure"  # role: set_c
SIZE = "Organizations"  # role: size

# Data: one row per set or overlap, SIZE is inclusive (the AWS and Google Cloud row counts the triple overlap too).
# Replace this block with your own table, for example df = pd.read_csv("overlaps.csv")
df = pd.DataFrame(
    {
        SET_A: [True, False, False, True, True, False, True],
        SET_B: [False, True, False, True, False, True, True],
        SET_C: [False, False, True, False, True, True, True],
        SIZE: [120, 95, 75, 35, 28, 22, 12],
    }
)

# Plot: reads only df and the constants above
set_columns = [SET_A, SET_B, SET_C][:MAX_SETS]
table = df.dropna(subset=[*set_columns, SIZE]).drop_duplicates(subset=set_columns)
names = set_columns
size_of = {
    frozenset(name for name in names if flags[name]): size
    for flags, size in zip(table[names].astype(bool).to_dict("records"), table[SIZE], strict=True)
}
n_sets = len(names)


def inclusive(*idx):
    return size_of.get(frozenset(names[i] for i in idx), 0)


# Exclusive count of every region by inclusion-exclusion over the inclusive sizes
regions = {}
for mask in range(1, 2**n_sets):
    inside = [i for i in range(n_sets) if mask >> i & 1]
    outside = [i for i in range(n_sets) if not mask >> i & 1]
    count = 0
    for extra in range(2 ** len(outside)):
        added = [outside[j] for j in range(len(outside)) if extra >> j & 1]
        count += (-1) ** len(added) * inclusive(*inside, *added)
    regions[tuple(inside)] = count
total = sum(regions.values())

# Circle areas follow the set sizes; the distance of each pair is solved so the lens area follows the overlap
radii = np.sqrt(np.array([inclusive(i) for i in range(n_sets)]) / np.pi)


def lens_area(d, r1, r2):
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return np.pi * min(r1, r2) ** 2
    a1 = r1**2 * np.arccos((d**2 + r1**2 - r2**2) / (2 * d * r1))
    a2 = r2**2 * np.arccos((d**2 + r2**2 - r1**2) / (2 * d * r2))
    return a1 + a2 - 0.5 * np.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))


def pair_distance(i, j):
    return brentq(
        lambda d: lens_area(d, radii[i], radii[j]) - inclusive(i, j), abs(radii[i] - radii[j]), radii[i] + radii[j]
    )


centers = np.zeros((n_sets, 2))
if n_sets >= 2:
    centers[1] = (pair_distance(0, 1), 0.0)
if n_sets > 2:
    d01, d02, d12 = pair_distance(0, 1), pair_distance(0, 2), pair_distance(1, 2)
    cx = (d01**2 + d02**2 - d12**2) / (2 * d01)
    centers[2] = (cx, np.sqrt(max(d02**2 - cx**2, 0.0)))
centers -= centers.mean(axis=0)

# Region label anchors: the point of each region closest to its centroid
reach = np.abs(centers).max() + radii.max()
grid = np.linspace(-reach, reach, 700)
gx, gy = np.meshgrid(grid, grid)
inside_circle = [(gx - c[0]) ** 2 + (gy - c[1]) ** 2 <= r**2 for c, r in zip(centers, radii, strict=True)]
anchors = {}
for key in regions:
    cell = np.ones_like(gx, dtype=bool)
    for i in range(n_sets):
        cell &= inside_circle[i] if i in key else ~inside_circle[i]
    if cell.any():
        px, py = gx[cell], gy[cell]
        best = np.argmin((px - px.mean()) ** 2 + (py - py.mean()) ** 2)
        anchors[key] = (px[best], py[best])

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.03, right=0.97, bottom=0.08, top=0.93)
ax.set_facecolor(PAGE_BG)

# Axes limits: the circles plus room for the set labels above and below them
label_room = radii.max() * 0.45
x_lo, x_hi = (centers[:, 0] - radii).min(), (centers[:, 0] + radii).max()
y_lo, y_hi = (centers[:, 1] - radii).min() - label_room, (centers[:, 1] + radii).max() + label_room
half = max(x_hi - x_lo, y_hi - y_lo) / 2 * 1.03
ax.set_xlim((x_lo + x_hi) / 2 - half, (x_lo + x_hi) / 2 + half)
ax.set_ylim((y_lo + y_hi) / 2 - half, (y_lo + y_hi) / 2 + half)
ax.set_aspect("equal")
ax.axis("off")

# seaborn draws the circles: one scatter marker per set, its area (s, in points squared) following the set size
ax.apply_aspect()
points_per_unit = ax.get_window_extent().width * 72 / fig.dpi / (2 * half)
circles = pd.DataFrame({"x": centers[:, 0], "y": centers[:, 1], "set": names, "diameter": 2 * radii * points_per_unit})
sns.scatterplot(
    data=circles,
    x="x",
    y="y",
    hue="set",
    palette=IMPRINT_PALETTE[:n_sets],
    s=circles["diameter"] ** 2,
    alpha=0.4,
    linewidth=0,
    legend=False,
    ax=ax,
)
for i, (center, radius) in enumerate(zip(centers, radii, strict=True)):
    ax.add_patch(plt.Circle(center, radius, fill=False, edgecolor=IMPRINT_PALETTE[i], linewidth=1.8))
    # Set label outside its circle, pushed away from the middle of the diagram
    above = center[1] >= 0
    pos = center + np.array([0.0, (radius + radii.max() * 0.04) * (1 if above else -1)])
    ax.text(
        pos[0],
        pos[1],
        f"{names[i]}\n(n={inclusive(i)})",
        ha="center",
        va="bottom" if above else "top",
        fontsize=11,
        fontweight="bold",
        color=INK,
    )

for key, (x, y) in anchors.items():
    count = regions[key]
    ax.text(
        x,
        y,
        f"{count}\n({count / total * 100:.0f}%)",
        ha="center",
        va="center",
        fontsize=9,
        fontweight="bold",
        color=INK,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.85},
    )

# Style
ax.set_title("venn-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="bold", color=INK)
fig.text(
    0.5,
    0.03,
    f"{total} organizations in total; circle areas follow the set sizes",
    ha="center",
    va="bottom",
    fontsize=8,
    style="italic",
    color=INK_SOFT,
)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
