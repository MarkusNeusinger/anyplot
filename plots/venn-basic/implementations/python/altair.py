""" anyplot.ai
venn-basic: Venn Diagram
Library: altair 6.3.0 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-26
"""

import math
import os
from itertools import combinations

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per set in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SET_A = "Reed Lake"  # role: set_a
SET_B = "Mill Lake"  # role: set_b
SET_C = "Upper Lake"  # role: set_c
COUNT = "Bird species"  # role: size
SET_COLUMNS = [SET_A, SET_B, SET_C]

# Constants
SET_NOUN = "lakes"  # what the sets are, for the subtitle
NUMBER_WORDS = {1: "one", 2: "two", 3: "three"}
CANVAS_W = 600  # chart width in px; the circles span 90 % of it
VIEW_W, VIEW_H = 580, 544  # drawable area left by padding, title and subtitle, one pixel per data unit

# Data: replace this block with your own table, for example df = pd.read_csv("regions.csv")
# One row per set, per pair and for all three; True/False columns flag the sets, the count is inclusive
# (the Reed-and-Mill row also holds the birds seen at all three lakes).
df = pd.DataFrame(
    {
        SET_A: [True, False, False, True, True, False, True],
        SET_B: [False, True, False, True, False, True, True],
        SET_C: [False, False, True, False, True, True, True],
        COUNT: [56, 44, 34, 24, 17, 16, 11],
    }
)

# Plot: reads only df and the constants above
n_sets = len(SET_COLUMNS)
membership = df[SET_COLUMNS].fillna(False).to_numpy(dtype=bool)
inclusive = {frozenset(np.flatnonzero(row)): float(c) for row, c in zip(membership, df[COUNT].fillna(0), strict=True)}

# Exclusive count of each combination of sets, by inclusion-exclusion over the inclusive counts
regions_all = [frozenset(c) for k in range(1, n_sets + 1) for c in combinations(range(n_sets), k)]
exclusive = {
    r: sum((-1) ** (len(t) - len(r)) * inclusive.get(t, 0.0) for t in regions_all if r <= t) for r in regions_all
}
total = sum(max(v, 0.0) for v in exclusive.values())

sizes = np.array([inclusive.get(frozenset([i]), 0.0) for i in range(n_sets)])
radii_unit = np.sqrt(sizes / sizes.max())


def lens_area(r1, r2, d):
    """Area of the intersection of two circles whose centers are d apart."""
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return math.pi * min(r1, r2) ** 2
    a1 = r1**2 * math.acos((d**2 + r1**2 - r2**2) / (2 * d * r1))
    a2 = r2**2 * math.acos((d**2 + r2**2 - r1**2) / (2 * d * r2))
    kite = 0.5 * math.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))
    return a1 + a2 - kite


def center_distance(r1, r2, overlap_share):
    """Distance at which the lens covers overlap_share of the largest circle's area (bisection)."""
    target = overlap_share * math.pi
    lo, hi = abs(r1 - r2), r1 + r2
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if lens_area(r1, r2, mid) > target else (lo, mid)
    return (lo + hi) / 2


def distance(i, j):
    """Center distance for which the whole overlap of sets i and j, the middle included, has its count's share."""
    return center_distance(radii_unit[i], radii_unit[j], inclusive.get(frozenset([i, j]), 0.0) / sizes.max())


# Place the circles: first at the origin, second to its right, third from the triangle of distances
centers = np.zeros((n_sets, 2))
if n_sets > 1:
    centers[1, 0] = distance(0, 1)
if n_sets > 2:
    d01, d02, d12 = distance(0, 1), distance(0, 2), distance(1, 2)
    x2 = (d01**2 + d02**2 - d12**2) / (2 * d01)
    centers[2] = [x2, math.sqrt(max(d02**2 - x2**2, 0.0))]

# One scale for x and y: the circles span 90 % of the chart width and stay inside the view's height
lo_xy = (centers - radii_unit[:, None]).min(axis=0)
hi_xy = (centers + radii_unit[:, None]).max(axis=0)
scale = min(0.9 * CANVAS_W / (hi_xy[0] - lo_xy[0]), 0.96 * VIEW_H / (hi_xy[1] - lo_xy[1]))
centers = (centers - (lo_xy + hi_xy) / 2) * scale
radii = radii_unit * scale

# Each region's label sits at the point deepest inside it (farthest from every circle outline)
gx, gy = np.meshgrid(np.arange(-VIEW_W / 2, VIEW_W / 2, 1.0), np.arange(-VIEW_H / 2, VIEW_H / 2, 1.0))
dist = np.stack([np.hypot(gx - cx, gy - cy) for cx, cy in centers])
inside = dist < radii[:, None, None]
depth = np.abs(dist - radii[:, None, None]).min(axis=0)


def region_name(region):
    names = [SET_COLUMNS[i] for i in sorted(region)]
    if len(names) == 1:
        return f"{names[0]} only"
    if len(names) == n_sets:
        return f"All {NUMBER_WORDS.get(n_sets, n_sets)} {SET_NOUN}"
    return " and ".join(names) + " only"


region_rows = []
for region in regions_all:
    count = exclusive[region]
    flags = np.array([i in region for i in range(n_sets)])
    mask = (inside == flags[:, None, None]).all(axis=0)
    if count > 0 and mask.any():
        k = np.argmax(np.where(mask, depth, -1.0))
        region_rows.append(
            {
                "x": gx.ravel()[k],
                "y": gy.ravel()[k],
                "text": f"{count:g}",
                "tip": f"{region_name(region)}: {count:g} {COUNT.lower()}",
            }
        )
regions = pd.DataFrame(region_rows)

# Name and total of each set stand in the free canvas corner on the side facing away from the layout's middle
LABEL_SIZE = 14
LINE_GAP = LABEL_SIZE + 5
outward = centers - centers.mean(axis=0)
side_x = np.where(outward[:, 0] < 0, -1.0, 1.0)
side_y = np.where(outward[:, 1] < -1e-9, -1.0, 1.0)
label_rows = []
for i, name in enumerate(SET_COLUMNS):
    total_line = f"{sizes[i]:g} {COUNT.lower()}"
    half_w = 0.3 * LABEL_SIZE * max(len(name), len(total_line))
    x = side_x[i] * (VIEW_W / 2 - half_w - 6)
    y_name = VIEW_H / 2 - 12 if side_y[i] > 0 else LINE_GAP - VIEW_H / 2 + 12  # name above its total
    y_total = y_name - LINE_GAP
    label_rows += [{"x": x, "y": y_name, "text": name}, {"x": x, "y": y_total, "text": total_line}]
set_labels = pd.DataFrame(label_rows)

sets = pd.DataFrame(
    {
        "x": centers[:, 0],
        "y": centers[:, 1],
        "set": SET_COLUMNS,
        "size_px": (2 * radii) ** 2,  # a Vega circle symbol's size is its squared diameter
        "tip": [f"{name}: {s:g} {COUNT.lower()}" for name, s in zip(SET_COLUMNS, sizes, strict=True)],
    }
)

x_scale = alt.Scale(domain=[-VIEW_W / 2, VIEW_W / 2])
y_scale = alt.Scale(domain=[-VIEW_H / 2, VIEW_H / 2])
set_colors = alt.Scale(domain=SET_COLUMNS, range=IMPRINT_PALETTE)
x_enc = alt.X("x:Q", scale=x_scale, axis=None)
y_enc = alt.Y("y:Q", scale=y_scale, axis=None)

# Translucent fills first, then every outline in front of all fills; the size follows the set size
fills = (
    alt.Chart(sets)
    .mark_circle(fillOpacity=0.3, strokeWidth=0)
    .encode(
        x=x_enc,
        y=y_enc,
        size=alt.Size("size_px:Q", scale=None, legend=None),
        fill=alt.Fill("set:N", scale=set_colors, legend=None),
        tooltip=alt.Tooltip("tip:N", title=""),
    )
)
outlines = (
    alt.Chart(sets)
    .mark_circle(fillOpacity=0, strokeOpacity=1, strokeWidth=2.5)
    .encode(
        x=x_enc,
        y=y_enc,
        size=alt.Size("size_px:Q", scale=None, legend=None),
        stroke=alt.Stroke("set:N", scale=set_colors, legend=None),
    )
)

region_counts = (
    alt.Chart(regions)
    .mark_text(fontSize=15, fontWeight="bold", color=INK)
    .encode(x=x_enc, y=y_enc, text="text:N", tooltip=alt.Tooltip("tip:N", title=""))
)

set_names = (
    alt.Chart(set_labels)
    .mark_text(fontSize=LABEL_SIZE, fontWeight="bold", color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, text="text:N")
)

# Style
chart = (
    alt.layer(fills, outlines, region_counts, set_names)
    .properties(
        width=600,
        height=600,
        background=PAGE_BG,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title(
            "venn-basic · python · altair · anyplot.ai",
            subtitle=f"{COUNT} seen at {NUMBER_WORDS.get(n_sets, n_sets)} {SET_NOUN}, {total:g} altogether",
            fontSize=16,
            subtitleFontSize=13,
            anchor="middle",
            color=INK,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
)

# Save outputs, padding (never cropping) the PNG up to the 2400 x 2400 canvas
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TARGET_W, TARGET_H = 2400, 2400
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.width > TARGET_W or img.height > TARGET_H:
    raise SystemExit(f"vl-convert produced {img.width}x{img.height}, exceeds {TARGET_W}x{TARGET_H}")
if img.size != (TARGET_W, TARGET_H):
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
