""" anyplot.ai
map-street-network: City Street Network Map by Road Class
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from mpl_toolkits.axes_grid1.anchored_artists import AnchoredSizeBar
from scipy.spatial import Delaunay


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ROAD_WIDTH = {"residential": 0.45, "tertiary": 0.9, "secondary": 1.5, "primary": 2.5}  # line width (pt) per road class
AREA_COLOR = {"water": IMPRINT_PALETTE[2], "park": IMPRINT_PALETTE[0]}  # semantic: water blue, park green
AREA_ALPHA = 0.32 if THEME == "light" else 0.42

# Columns: set these to your table's column names
FEATURE_ID = "Feature id"  # role: feature_id
VERTEX_ORDER = "Vertex order"  # role: vertex_order
EAST = "East (m)"  # role: x_m
NORTH = "North (m)"  # role: y_m
FEATURE_CLASS = "Feature class"  # role: feature_class

# Data: replace this block with your own table, for example df = pd.read_csv("streets.csv")
np.random.seed(42)
extent = 3000.0
features = []


def add_feature(points, feature_class):
    features.append((feature_class, np.asarray(points, dtype=float)))


def river_y(x):
    return 1250 - 0.21 * x + 70 * np.sin(x / 350)


def inside(points, polygon, margin=0.0):
    """Even-odd ray test, True where a point lies in the polygon or within margin of it (8 probe offsets)."""
    probe = np.atleast_2d(points)[:, None, :] + margin * np.vstack(
        [[0, 0], np.exp(1j * np.arange(8) * np.pi / 4).view(float).reshape(8, 2)]
    )
    x, y = probe[..., 0, None], probe[..., 1, None]
    x0, y0, x1, y1 = polygon[:, 0], polygon[:, 1], np.roll(polygon[:, 0], -1), np.roll(polygon[:, 1], -1)
    crosses = ((y0 > y) != (y1 > y)) & (x < x0 + (y - y0) * (x1 - x0) / np.where(y1 == y0, 1e-9, y1 - y0))
    return (crosses.sum(axis=-1) % 2 == 1).any(axis=1)


# Harbour bay in the south-east, bounded by a wavy coastline
t = np.linspace(0, 1, 40)
coast = np.column_stack([1650 + 1350 * t + 45 * np.sin(6 * np.pi * t), 1400 * t - 40 * np.sin(5 * np.pi * t)])
sea = np.vstack([coast, [[extent, 0.0]]])
add_feature(sea, "water")

# River flowing east into the bay
river_x = np.linspace(0, 2600, 40)
centre = np.column_stack([river_x, river_y(river_x)])
centre = centre[: np.argmax(inside(centre, sea)) + 1]  # the river ends where it reaches the bay
tangent = np.gradient(centre, axis=0)
normal = np.column_stack([-tangent[:, 1], tangent[:, 0]]) / np.hypot(tangent[:, 0], tangent[:, 1])[:, None]
river = np.vstack([centre + 45 * normal, (centre - 45 * normal)[::-1]])
add_feature(river, "water")

# Parks: one beside the river, one in the northern suburbs, one inside the grid quarter
angle = np.linspace(0, 2 * np.pi, 28, endpoint=False)
park_shapes = [
    np.column_stack([560 + 250 * np.cos(angle), 1430 + 120 * np.sin(angle)]),
    np.column_stack([2480 + 260 * np.cos(angle), 2700 + 170 * np.sin(angle) * (1 + 0.15 * np.cos(2 * angle))]),
]
grid_angle = np.radians(12)
grid_u = np.array([np.cos(grid_angle), np.sin(grid_angle)])
grid_v = np.array([-np.sin(grid_angle), np.cos(grid_angle)])
grid_origin = np.array([-400.0, -500.0])
park_shapes.append(
    np.array([grid_origin + a * 120 * grid_u + b * 100 * grid_v for a, b in [(8, 7), (11, 7), (11, 9), (8, 9)]])
)
for shape in park_shapes:
    add_feature(shape, "park")


def is_open(points, margin):
    """True where a point is on land, outside every park and inside the map."""
    points = np.atleast_2d(points)
    blocked = inside(points, sea, margin) | inside(points, river, margin)
    for park in park_shapes:
        blocked |= inside(points, park)
    on_map = np.all((points > 10) & (points < extent - 10), axis=1)
    return on_map & ~blocked


# Old centre: irregular short streets inside a ring road
hub = np.array([1150.0, 1950.0])
ring_angle = np.linspace(0, 2 * np.pi, 37)
ring_radius = 480 * (1 + 0.06 * np.sin(3 * ring_angle) + 0.03 * np.cos(5 * ring_angle))
ring = hub + ring_radius[:, None] * np.column_stack([np.cos(ring_angle), np.sin(ring_angle)])
add_feature(ring, "primary")

core = []
for candidate in hub + np.random.uniform(-430, 430, size=(3000, 2)):
    inside_ring = np.hypot(*(candidate - hub)) < 0.86 * 480
    if inside_ring and all(np.hypot(*(candidate - p)) > 62 for p in core):
        core.append(candidate)
nodes = np.vstack([core, ring[:-1]])
ring_start = len(core)
edges = set()
for simplex in Delaunay(nodes).simplices:
    for i, j in [(0, 1), (1, 2), (0, 2)]:
        edges.add(tuple(sorted((simplex[i], simplex[j]))))
for i, j in sorted(edges):
    a, b = nodes[i], nodes[j]
    if (i >= ring_start and j >= ring_start) or np.hypot(*(b - a)) > 150 or np.random.rand() < 0.22:
        continue
    direction = (b - a) / np.hypot(*(b - a))
    bend = (a + b) / 2 + np.random.normal(0, 14) * np.array([-direction[1], direction[0]])
    add_feature([a, bend, b], "residential")

# Radial main roads leaving the ring; two of them cross the river as bridges
for k, start in enumerate([20, 80, 140, 200, 250, 295, 340]):
    radius = np.linspace(0, 2400, 36)
    theta = np.radians(start) + 0.07 * np.sin(radius / 600 + k)
    base_radius = np.interp(np.radians(start) % (2 * np.pi), ring_angle, ring_radius)
    road = hub + (base_radius + radius)[:, None] * np.column_stack([np.cos(theta), np.sin(theta)])
    road[0] = hub + base_radius * np.array([np.cos(np.radians(start)), np.sin(np.radians(start))])
    on_land = np.all((road > 0) & (road < extent), axis=1) & ~inside(road, sea)
    stop = np.argmin(on_land) if not on_land.all() else len(road)
    add_feature(road[:stop], "primary")

# Spider-web suburbs north of the river: concentric arcs joined by short spokes
arcs = []
for r in np.arange(620, 2300, 140):
    theta = np.arange(0, 2 * np.pi, 115 / r)
    points = hub + r * np.column_stack([np.cos(theta), np.sin(theta)]) + np.random.normal(0, 9, (len(theta), 2))
    keep = is_open(points, 60) & (points[:, 1] > river_y(points[:, 0]) + 60)
    arcs.append((r, points, keep))
    road_class = "secondary" if r == 900 else "residential"
    for i in range(len(points)):
        j = (i + 1) % len(points)
        if keep[i] and keep[j]:
            add_feature([points[i], points[j]], road_class)
for (_, inner, inner_keep), (_, outer, outer_keep) in zip(arcs[:-1], arcs[1:], strict=False):
    for i in range(0, len(inner), 3):
        j = np.argmin(np.hypot(*(outer - inner[i]).T))
        if inner_keep[i] and outer_keep[j]:
            add_feature([inner[i], outer[j]], "residential")

# Rectangular grid quarter south of the river
a_index, b_index = np.meshgrid(np.arange(32), np.arange(22), indexing="ij")
grid = grid_origin + a_index[..., None] * 120 * grid_u + b_index[..., None] * 100 * grid_v
grid_keep = is_open(grid.reshape(-1, 2), 40).reshape(a_index.shape) & (grid[..., 1] < river_y(grid[..., 0]) - 60)
for a in range(32):
    for b in range(22):
        for da, db in [(1, 0), (0, 1)]:
            if a + da < 32 and b + db < 22 and grid_keep[a, b] and grid_keep[a + da, b + db]:
                if da and b % 4 == 0:
                    road_class = "tertiary"
                elif db and a % 6 == 0:
                    road_class = "secondary"
                else:
                    road_class = "residential"
                add_feature([grid[a, b], grid[a + da, b + db]], road_class)

# Embankment roads along both river banks, and a promenade along the bay
for side in (1, -1):
    bank = centre + side * 78 * normal
    bank = bank[~inside(bank, sea, 30)]
    add_feature(bank, "tertiary")
coast_normal = np.column_stack([-np.gradient(coast[:, 1]), np.gradient(coast[:, 0])])
promenade = coast + 70 * coast_normal / np.hypot(coast_normal[:, 0], coast_normal[:, 1])[:, None]
add_feature(promenade[np.all((promenade > 0) & (promenade < extent), axis=1)], "secondary")

df = pd.DataFrame(
    [
        (1001 + fid, order, x, y, feature_class)
        for fid, (feature_class, points) in enumerate(features)
        for order, (x, y) in enumerate(points)
    ],
    columns=[FEATURE_ID, VERTEX_ORDER, EAST, NORTH, FEATURE_CLASS],
)

# Plot: reads only df and the constants above
shapes = {
    feature_class: [
        rows.sort_values(VERTEX_ORDER)[[EAST, NORTH]].to_numpy() for _, rows in group.groupby(FEATURE_ID, sort=False)
    ]
    for feature_class, group in df.groupby(FEATURE_CLASS, sort=False)
}
road_classes = sorted(
    (c for c in shapes if c not in AREA_COLOR), key=lambda c: ROAD_WIDTH.get(c, min(ROAD_WIDTH.values()))
)
area_classes = [c for c in AREA_COLOR if c in shapes]
# Quiet area fills: each colour blended into the page, opaque, so overlapping water shapes merge seamlessly
area_fill = {
    c: AREA_ALPHA * np.array(to_rgb(AREA_COLOR[c])) + (1 - AREA_ALPHA) * np.array(to_rgb(PAGE_BG)) for c in area_classes
}

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0.04, 0.115, 0.92, 0.80])
ax.set_facecolor(PAGE_BG)

for feature_class in area_classes:
    for outline in shapes[feature_class]:
        ax.fill(outline[:, 0], outline[:, 1], color=area_fill[feature_class], linewidth=0, zorder=1)

# Higher road classes are drawn later, so they sit on top of the thin streets they cross
for rank, feature_class in enumerate(road_classes):
    width = ROAD_WIDTH.get(feature_class, min(ROAD_WIDTH.values()))
    ax.add_collection(
        LineCollection(
            shapes[feature_class], colors=INK, linewidths=width, capstyle="round", joinstyle="round", zorder=2 + rank
        )
    )

x_min, x_max = df[EAST].min(), df[EAST].max()
y_min, y_max = df[NORTH].min(), df[NORTH].max()
pad = 0.01 * max(x_max - x_min, y_max - y_min)
ax.set_xlim(x_min - pad, x_max + pad)
ax.set_ylim(y_min - pad, y_max + pad)
ax.set_aspect("equal")
ax.set_axis_off()

# Scale bar: a round 1-2-5 length near a sixth of the map width
raw = (x_max - x_min) / 6
magnitude = 10 ** np.floor(np.log10(raw))
bar_length = max(step for step in (1, 2, 5) if step * magnitude <= raw) * magnitude
bar_label = f"{bar_length:g} m" if bar_length < 1000 else f"{bar_length / 1000:g} km"
scale_bar = AnchoredSizeBar(
    ax.transData,
    bar_length,
    bar_label,
    loc="lower right",
    pad=0.6,
    borderpad=0.4,
    color=INK,
    frameon=False,
    size_vertical=pad * 0.6,
    fontproperties={"size": 8},
)
ax.add_artist(scale_bar)
ax.text(
    0.985,
    0.085,
    "An invented town, generated\nfrom a fixed random seed",
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=7,
    color=INK_MUTED,
    style="italic",
    zorder=10,
)

# Style
title = "Invented Harbour Town · map-street-network · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, y=0.965)

handles = [
    Line2D(
        [],
        [],
        color=INK,
        linewidth=ROAD_WIDTH.get(c, min(ROAD_WIDTH.values())),
        solid_capstyle="round",
        label=c.capitalize(),
    )
    for c in reversed(road_classes)
]
handles += [Patch(facecolor=area_fill[c], edgecolor="none", label=c.capitalize()) for c in area_classes]
legend = fig.legend(
    handles=handles,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.012),
    ncol=len(handles),
    fontsize=8,
    title=f"{FEATURE_CLASS}: roads by line width, areas by colour",
    title_fontsize=8,
    frameon=False,
    handlelength=2.4,
    columnspacing=1.4,
)
plt.setp(legend.get_texts(), color=INK_SOFT)
legend.get_title().set_color(INK_SOFT)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
