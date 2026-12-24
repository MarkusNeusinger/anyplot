""" anyplot.ai
map-street-network: City Street Network Map by Road Class
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
ROAD_ORDER = ["residential", "tertiary", "secondary", "primary"]  # drawn in this order: higher classes on top
ROAD_WIDTH = {"residential": 0.5, "tertiary": 0.95, "secondary": 1.6, "primary": 2.5}  # line width in points
AREA_COLOR = {"water": IMPRINT_PALETTE[2], "park": IMPRINT_PALETTE[0]}  # semantic: water→blue, grass→green
AREA_ALPHA = 0.3  # quiet fills, so the streets stay the subject

# Columns: set these to your table's column names
FEATURE_ID = "Feature ID"  # role: feature_id
VERTEX_ORDER = "Vertex order"  # role: vertex_order
EAST = "East (m)"  # role: x_m
NORTH = "North (m)"  # role: y_m
FEATURE_CLASS = "Feature class"  # role: feature_class

# Data: replace this block with your own table, for example df = pd.read_csv("street_vertices.csv")
rng = np.random.default_rng(7)
extent = 3000.0
center = np.array([1850.0, 1850.0])
ring_r, plaza_r, bank_half = 480.0, 70.0, 45.0
features = []  # (feature class, vertex array)


def river_y(x):
    return 620 + 110 * np.sin(2 * np.pi * x / 2200) + 40 * np.sin(2 * np.pi * x / 700 + 1.0)


# River and parks
bank_x = np.linspace(0, extent, 61)
features.append(
    ("water", np.r_[np.c_[bank_x, river_y(bank_x) + bank_half], np.c_[bank_x, river_y(bank_x) - bank_half][::-1]])
)
park_ang = np.linspace(0, 2 * np.pi, 24, endpoint=False)
park_wobble = rng.uniform(0.92, 1.08, 24)
north_park = np.c_[2560 + 230 * park_wobble * np.cos(park_ang), 2620 + 150 * park_wobble * np.sin(park_ang)]
south_x = np.linspace(1050, 1650, 13)
south_park = np.r_[np.c_[south_x, river_y(south_x) - bank_half - 20], np.c_[south_x, river_y(south_x) - 230][::-1]]
plaza = center + (plaza_r - 18) * np.c_[np.cos(park_ang[::2]), np.sin(park_ang[::2])]
for park in (north_park, south_park, plaza):
    features.append(("park", park))

# Ring road around the old center, river bank roads and the radial main roads
ring_ang = np.deg2rad(np.arange(0, 360, 5))
ring = center + ring_r * np.c_[np.cos(ring_ang), np.sin(ring_ang)]
ring_closed = np.r_[ring, ring[:1]]
features += [("secondary", ring_closed[q * 18 : q * 18 + 19]) for q in range(4)]  # four arcs of at most 40 vertices
road_x = np.linspace(0, extent, 37)
north_bank = np.c_[road_x, river_y(road_x) + bank_half + 25]
south_bank = np.c_[road_x, river_y(road_x) - bank_half - 25]
features += [("secondary", north_bank), ("tertiary", south_bank)]
anchors = [ring, north_bank, south_bank]
for deg in (15, 75, 135, 180, 230, 290):
    d = np.array([np.cos(np.deg2rad(deg)), np.sin(np.deg2rad(deg))])
    start = ring[deg // 5]
    exits = [((extent if d[k] > 0 else 0) - start[k]) / d[k] for k in (0, 1) if abs(d[k]) > 1e-9]
    radial = start + np.linspace(0, min(exits), 14)[:, None] * d
    features.append(("primary", radial))
    anchors.append(radial)
    inner = center + np.linspace(ring_r, plaza_r, 6)[:, None] * d
    inner[1:-1] += rng.normal(0, 16, (4, 2))
    features.append(("tertiary", inner))
    anchors.append(inner)
plaza_loop = center + plaza_r * np.c_[np.cos(park_ang[::2]), np.sin(park_ang[::2])]
features.append(("tertiary", np.r_[plaza_loop, plaza_loop[:1]]))
anchors.append(plaza_loop)

# Rectangular grid quarter in the west, one block per street segment; one avenue bridges the river
grid_x = np.arange(150, 1251, 110)
grid_y = np.arange(1100, 2851, 125)
for r, y in enumerate(grid_y):
    if y != center[1]:  # this row is the western radial road
        for c in range(len(grid_x) - 1):
            features.append(
                ("tertiary" if r % 4 == 0 else "residential", np.array([[grid_x[c], y], [grid_x[c + 1], y]]))
            )
for c, x in enumerate(grid_x):
    road = "secondary" if x == 700 else "tertiary" if c % 4 == 0 else "residential"
    for r in range(len(grid_y) - 1):
        features.append((road, np.array([[x, grid_y[r]], [x, grid_y[r + 1]]])))
features.append(("secondary", np.c_[np.full(12, 700.0), np.linspace(grid_y[0], 0, 12)]))
gx, gy = np.meshgrid(grid_x, grid_y)
anchors.append(np.c_[gx.ravel(), gy.ravel()])
anchor_pts = np.vstack(anchors)

# Jittered lattices with missing links: organic suburbs north and south of the river,
# and a finer, more broken one for the short bent lanes of the old center inside the ring
for region, theta, spacing, keep in (("north", 8, 120.0, 0.88), ("south", -16, 130.0, 0.88), ("old", 27, 62.0, 0.7)):
    reach = int(1.5 * extent / spacing)
    ij = np.array([(i, j) for i in range(-reach // 3, reach) for j in range(-reach // 3, reach)])
    rot = np.array(
        [
            [np.cos(np.deg2rad(theta)), -np.sin(np.deg2rad(theta))],
            [np.sin(np.deg2rad(theta)), np.cos(np.deg2rad(theta))],
        ]
    )
    xy = (ij * spacing) @ rot.T + rng.normal(0, 0.18 * spacing, (len(ij), 2))
    river_gap = xy[:, 1] - river_y(xy[:, 0])
    from_center = np.hypot(*(xy - center).T)
    inside = (xy > 20).all(axis=1) & (xy < extent - 20).all(axis=1)
    if region == "north":
        free = (river_gap > bank_half + 55) & (from_center > ring_r + 60)
        free &= ~((xy[:, 0] < grid_x[-1] + 60) & (xy[:, 1] > grid_y[0] - 60))
    elif region == "south":
        free = river_gap < -bank_half - 55
    else:
        free = (from_center < ring_r - 25) & (from_center > plaza_r + 25)
    in_north_park = ((xy[:, 0] - 2560) / 230) ** 2 + ((xy[:, 1] - 2620) / 150) ** 2 < 1.2
    in_south_park = (abs(xy[:, 0] - south_x.mean()) < np.ptp(south_x) / 2 + 20) & (river_gap > -250) & (river_gap < 0)
    free &= ~(in_north_park | in_south_park)
    kept = {tuple(k): n for n, k in enumerate(ij) if inside[n] and free[n]}
    for (i, j), n in kept.items():
        for di, dj in ((1, 0), (0, 1)):
            m = kept.get((i + di, j + dj))
            main_line = region != "old" and (j if di else i) % 5 == 0
            if m is not None and (main_line or rng.random() < keep):
                features.append(("tertiary" if main_line else "residential", xy[[n, m]]))
        cut_off = any(inside[n] and (i + di, j + dj) not in kept for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        gaps = np.hypot(*(anchor_pts - xy[n]).T)
        if cut_off and gaps.min() < 1.3 * spacing:
            features.append(("residential", np.array([xy[n], anchor_pts[gaps.argmin()]])))

df = pd.concat(
    [
        pd.DataFrame(
            {
                FEATURE_ID: 1001 + k,
                VERTEX_ORDER: np.arange(len(pts)),
                EAST: pts[:, 0],
                NORTH: pts[:, 1],
                FEATURE_CLASS: cls,
            }
        )
        for k, (cls, pts) in enumerate(features)
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
df = df.sort_values([FEATURE_ID, VERTEX_ORDER])
is_street = df[FEATURE_CLASS].isin(ROAD_ORDER)
streets, areas = df[is_street], df[~is_street]
road_levels = [c for c in ROAD_ORDER if c in set(streets[FEATURE_CLASS])]
area_levels = list(dict.fromkeys(areas[FEATURE_CLASS].dropna()))
x_min, x_max = df[EAST].min(), df[EAST].max()
y_min, y_max = df[NORTH].min(), df[NORTH].max()
span = max(x_max - x_min, y_max - y_min)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
fig.subplots_adjust(left=0.03, right=0.97, top=0.9, bottom=0.06)

# Water and parks: quiet filled shapes beneath the streets
for _, shape in areas.groupby(FEATURE_ID, sort=False):
    fill = AREA_COLOR.get(shape[FEATURE_CLASS].iloc[0], INK_MUTED)
    ax.fill(shape[EAST], shape[NORTH], color=fill, alpha=AREA_ALPHA, linewidth=0, zorder=1)

# Streets: one ink color, width by road class, higher classes drawn last so they sit on top
sns.lineplot(
    data=streets,
    x=EAST,
    y=NORTH,
    units=FEATURE_ID,
    estimator=None,
    sort=False,
    size=FEATURE_CLASS,
    size_order=road_levels,
    sizes=ROAD_WIDTH,
    color=INK,
    legend=False,
    solid_capstyle="round",
    solid_joinstyle="round",
    ax=ax,
)

# Scale bar: a round 1-2-5 length near a fifth of the map width, in the strip below the map
raw = span / 5
step = 10 ** np.floor(np.log10(raw))
bar_len = max(m * step for m in (1, 2, 5) if m * step <= raw)
bar_y = y_min - 0.035 * span
ax.plot([x_min, x_min + bar_len], [bar_y, bar_y], color=INK, linewidth=2.2, solid_capstyle="butt")
for tick_x in (x_min, x_min + bar_len / 2, x_min + bar_len):
    ax.plot([tick_x, tick_x], [bar_y, bar_y + 0.012 * span], color=INK, linewidth=1.1)
bar_text = f"{bar_len / 1000:g} km" if bar_len >= 1000 else f"{bar_len:g} m"
ax.text(x_min + bar_len + 0.015 * span, bar_y, bar_text, fontsize=8, color=INK_SOFT, va="center")

# Style
ax.set_aspect("equal")
ax.set_xlim(x_min - 0.01 * span, x_max + 0.01 * span)
ax.set_ylim(y_min - 0.055 * span, y_max + 0.01 * span)
ax.set_axis_off()
fig.suptitle("map-street-network · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.965)
fig.text(
    0.5,
    0.925,
    f"Street network of an invented river city, generated with a fixed seed · "
    f"{(x_max - x_min) / 1000:.0f} km × {(y_max - y_min) / 1000:.0f} km",
    ha="center",
    fontsize=8,
    color=INK_SOFT,
)
handles = [
    Line2D([], [], color=INK, linewidth=ROAD_WIDTH[c], solid_capstyle="round", label=c.capitalize())
    for c in road_levels[::-1]
]
handles += [
    Patch(facecolor=AREA_COLOR.get(c, INK_MUTED), alpha=AREA_ALPHA, linewidth=0, label=c.capitalize())
    for c in area_levels
]
fig.legend(
    handles=handles,
    loc="lower center",
    ncol=len(handles),
    bbox_to_anchor=(0.5, 0.012),
    fontsize=8,
    frameon=False,
    handlelength=2.2,
    columnspacing=1.6,
    labelcolor=INK_SOFT,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
