""" anyplot.ai
venn-basic: Venn Diagram
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-26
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
CIRCLE_SHARE = 0.84  # share of the canvas height that the circles fill
BOTTOM_MARGIN = 0.04  # free canvas height below the circles, as a share of the canvas

# Columns: set these to your table's column names; each set column is named after its set
SET_A = "Newspaper"  # role: set_a
SET_B = "Television"  # role: set_b
SET_C = "Social media"  # role: set_c
SIZE = "Respondents"  # role: size

# Data: one row per set or overlap, SIZE is inclusive (the Newspaper and Television row counts the triple overlap too).
# Replace this block with your own table, for example df = pd.read_csv("overlaps.csv")
df = pd.DataFrame(
    {
        SET_A: [True, False, False, True, True, False, True],
        SET_B: [False, True, False, True, False, True, True],
        SET_C: [False, False, True, False, True, True, True],
        SIZE: [207, 372, 332, 113, 84, 131, 59],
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
fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
ax.set_facecolor(PAGE_BG)

# Axes limits: the circles fill CIRCLE_SHARE of the canvas height, with a small margin below and room for the title above
y_lo, y_hi = (centers[:, 1] - radii).min(), (centers[:, 1] + radii).max()
x_mid = ((centers[:, 0] - radii).min() + (centers[:, 0] + radii).max()) / 2
span = (y_hi - y_lo) / CIRCLE_SHARE
ax.set_xlim(x_mid - span / 2, x_mid + span / 2)
ax.set_ylim(y_lo - BOTTOM_MARGIN * span, y_lo - BOTTOM_MARGIN * span + span)
ax.set_aspect("equal")
ax.axis("off")

# seaborn draws the circles: one scatter marker per set, its area (s, in points squared) following the set size
ax.apply_aspect()
points_per_unit = ax.get_window_extent().width * 72 / fig.dpi / span
circles = pd.DataFrame({"x": centers[:, 0], "y": centers[:, 1], "set": names, "diameter": 2 * radii * points_per_unit})
sns.scatterplot(
    data=circles,
    x="x",
    y="y",
    hue="set",
    palette=IMPRINT_PALETTE[:n_sets],
    s=circles["diameter"] ** 2,
    alpha=0.25,
    linewidth=0,
    legend=False,
    ax=ax,
)
x_left, x_right = ax.get_xlim()
y_bottom, y_top = ax.get_ylim()
for i, (center, radius) in enumerate(zip(centers, radii, strict=True)):
    # Outline in front of the fills, thick enough to follow all the way round
    ax.add_patch(plt.Circle(center, radius, fill=False, edgecolor=IMPRINT_PALETTE[i], linewidth=3.2, zorder=3))
    # Set name and total in the free corner beside its circle: the side its circle leaves free, the top for the upper circle
    upper = center[1] > 0
    left = center[0] > x_mid if upper else center[0] < x_mid
    ax.text(
        x_left + 0.03 * span if left else x_right - 0.03 * span,
        (y_top - 0.2 * span) if upper else (y_bottom + 0.03 * span),
        f"{names[i]}\n(n={inclusive(i)})",
        ha="left" if left else "right",
        va="top" if upper else "bottom",
        fontsize=13,
        fontweight="bold",
        color=INK,
        zorder=5,
    )

for key, (x, y) in anchors.items():
    ax.text(x, y, f"{regions[key]}", ha="center", va="center", fontsize=14, fontweight="bold", color=INK, zorder=5)

# Style
ax.set_title("venn-basic · python · seaborn · anyplot.ai", fontsize=13, fontweight="bold", color=INK, y=0.975, va="top")
fig.text(
    0.5,
    0.932,
    f"Where survey respondents get their news, {total} people altogether",
    ha="center",
    va="top",
    fontsize=9.5,
    style="italic",
    color=INK_SOFT,
)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
