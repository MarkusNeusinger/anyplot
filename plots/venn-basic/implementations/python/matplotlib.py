"""anyplot.ai
venn-basic: Venn Diagram
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
from itertools import combinations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Circle
from scipy import ndimage
from scipy.ndimage import distance_transform_edt
from scipy.optimize import brentq


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
SET_A = "Leaf"  # role: set_a
SET_B = "Root"  # role: set_b
SET_C = "Flower"  # role: set_c
SIZE = "Genes switched on"  # role: size

# Data: invented gene counts of a plant. One row per set and per overlap,
# sizes inclusive (an overlap counts the genes of every larger overlap it contains).
df = pd.DataFrame(
    {
        SET_A: [True, False, False, True, True, False, True],
        SET_B: [False, True, False, True, False, True, True],
        SET_C: [False, False, True, False, True, True, True],
        SIZE: [9874, 10731, 9947, 7938, 7612, 7391, 6609],
    }
)

# Plot
names = [c for c in df.columns if c != SIZE]
rows = {frozenset(n for n in names if row[n]): row[SIZE] for _, row in df.iterrows()}


def size_of(members):
    """Inclusive size of a combination; one missing from the table is bounded by the rows that contain it."""
    return max([v for k, v in rows.items() if frozenset(members) <= k], default=0)


sizes = {frozenset(c): size_of(c) for k in range(1, len(names) + 1) for c in combinations(names, k)}
set_sizes = [sizes[frozenset([n])] for n in names]
radii = [np.sqrt(s / np.pi) for s in set_sizes]  # circle areas follow the set sizes


def lens_area(d, r1, r2):
    """Overlap area of two circles whose centers are d apart."""
    p1 = r1**2 * np.arccos(np.clip((d**2 + r1**2 - r2**2) / (2 * d * r1), -1, 1))
    p2 = r2**2 * np.arccos(np.clip((d**2 + r2**2 - r1**2) / (2 * d * r2), -1, 1))
    p3 = 0.5 * np.sqrt(max((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2), 0.0))
    return p1 + p2 - p3


def center_distance(overlap, r1, r2):
    """Distance at which two circles overlap by the given area."""
    lo, hi = abs(r1 - r2) + 1e-9, r1 + r2 - 1e-9
    if overlap <= lens_area(hi, r1, r2):
        return r1 + r2
    if overlap >= lens_area(lo, r1, r2):
        return abs(r1 - r2)
    return brentq(lambda d: lens_area(d, r1, r2) - overlap, lo, hi)


# Pairwise overlaps set the center distances; a third circle follows by triangulation
dist = {
    (i, j): center_distance(sizes[frozenset([names[i], names[j]])], radii[i], radii[j])
    for i, j in combinations(range(len(names)), 2)
}
centers = [[0.0, 0.0], [dist[0, 1], 0.0]]
for i in range(2, len(names)):
    cx_c = (dist[0, i] ** 2 - dist[1, i] ** 2 + dist[0, 1] ** 2) / (2 * dist[0, 1])
    centers.append([cx_c, np.sqrt(max(dist[0, i] ** 2 - cx_c**2, 0.0))])
centers = np.array(centers)
radii_col = np.array(radii)[:, None]

# Exclusive region sizes by membership code (bit i set = inside circle i), by inclusion-exclusion
exclusive = {}
for k in range(1, len(names) + 1):
    for members in combinations(range(len(names)), k):
        inner = frozenset(names[i] for i in members)
        rest = [n for n in names if n not in inner]
        exclusive[sum(1 << i for i in members)] = sum(
            (-1) ** extra * sizes[inner | frozenset(more)]
            for extra in range(len(rest) + 1)
            for more in combinations(rest, extra)
        )
total = sum(exclusive.values())

# Frame: the circles span 82 % of the canvas width; the axes keep a square pixel grid
lo = (centers - radii_col).min(axis=0)
hi = (centers + radii_col).max(axis=0)
AX_BOTTOM, AX_TOP = 0.02, 0.86
span_x = (hi[0] - lo[0]) / 0.82
span_y = span_x * (AX_TOP - AX_BOTTOM)
mid = (lo + hi) / 2
x_min, x_max = mid[0] - span_x / 2, mid[0] + span_x / 2
y_min, y_max = mid[1] - span_y / 2, mid[1] + span_y / 2

# Label spot of each region: the point deepest inside it, i.e. farthest from every outline
gx, gy = np.meshgrid(np.linspace(x_min, x_max, 1000), np.linspace(y_min, y_max, int(1000 * span_y / span_x)))
inside = [(gx - cx) ** 2 + (gy - cy) ** 2 < r**2 for (cx, cy), r in zip(centers, radii, strict=True)]
membership = sum(m.astype(int) << i for i, m in enumerate(inside))

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes((0.0, AX_BOTTOM, 1.0, AX_TOP - AX_BOTTOM), facecolor=PAGE_BG)
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max)
ax.set_aspect("equal")
ax.axis("off")

# All fills first, then every outline in front of them
for i, ((cx, cy), r) in enumerate(zip(centers, radii, strict=True)):
    ax.add_patch(Circle((cx, cy), r, facecolor=IMPRINT_PALETTE[i], alpha=0.28, edgecolor="none", zorder=1))
for i, ((cx, cy), r) in enumerate(zip(centers, radii, strict=True)):
    ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=IMPRINT_PALETTE[i], linewidth=2.2, zorder=3))

# Region counts: each stands where its whole text box, outline width included, fits inside the region
renderer = fig.canvas.get_renderer()
px = (x_max - x_min) / gx.shape[1]
for code, count in exclusive.items():
    mask = membership == code
    if not mask.any():
        continue
    label = ax.text(0, 0, f"{count:,}", ha="center", va="center", fontsize=12, fontweight="bold", color=INK, zorder=4)
    for fontsize in (12, 11, 10, 9, 8):
        label.set_fontsize(fontsize)
        box = label.get_window_extent(renderer).transformed(ax.transData.inverted())
        pad = 0.008 * span_x
        half_w = int(np.ceil((box.width / 2 + pad) / px))
        half_h = int(np.ceil((box.height / 2 + pad) / px))
        fits = ndimage.minimum_filter(mask.astype(np.uint8), size=(2 * half_h + 1, 2 * half_w + 1), mode="constant") > 0
        if fits.any():
            break
    depth = distance_transform_edt(fits if fits.any() else mask)
    iy, ix = np.unravel_index(depth.argmax(), depth.shape)
    label.set_position((gx[iy, ix], gy[iy, ix]))

# Each set's name and total stand in the free canvas corner on its side of the diagram
middle = centers.mean(axis=0)
taken = set()
for name, (cx, cy), size in zip(names, centers, set_sizes, strict=True):
    away = np.array([cx, cy]) - middle
    side_x = 1 if away[0] >= 0 else -1
    side_y = 1 if away[1] > 0.1 * np.abs(centers - middle).max() else -1
    if (side_x, side_y) in taken:
        side_x = -side_x
    taken.add((side_x, side_y))
    ax.text(
        0.01 if side_x < 0 else 0.99,
        0.015 if side_y < 0 else 0.985,
        f"{name}\n{size:,}",
        transform=ax.transAxes,
        ha="left" if side_x < 0 else "right",
        va="bottom" if side_y < 0 else "top",
        fontsize=13,
        fontweight="bold",
        color=INK,
        linespacing=1.3,
    )

ax.set_title("venn-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=24)
ax.text(
    0.5,
    1.0,
    f"{SIZE} in {', '.join(n.lower() for n in names[:-1])} or {names[-1].lower()}, {total:,} altogether",
    transform=ax.transAxes,
    ha="center",
    va="bottom",
    fontsize=11,
    color=INK_SOFT,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
