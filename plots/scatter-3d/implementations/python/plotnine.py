""" anyplot.ai
scatter-3d: 3D Scatter Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-21
"""

import os

import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    labs,
    scale_fill_manual,
    scale_size_identity,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
AZIMUTH = np.radians(-52)  # rotation of the box about its vertical axis
ELEVATION = np.radians(24)  # how far the viewer looks down onto the floor
BOX = np.array([1.0, 1.0, 0.68])  # half-lengths of the drawn box along x, y, z


def project(x, y, z):
    """Orthographic view of box coordinates: screen x, screen y and depth (larger is nearer)."""
    rx = x * np.cos(AZIMUTH) - y * np.sin(AZIMUTH)
    ry = x * np.sin(AZIMUTH) + y * np.cos(AZIMUTH)
    return rx, z * np.cos(ELEVATION) + ry * np.sin(ELEVATION), z * np.sin(ELEVATION) - ry * np.cos(ELEVATION)


# Columns: set these to your table's column names
WING = "Wing length (mm)"  # role: x
TARSUS = "Tarsus length (mm)"  # role: y
MASS = "Body mass (g)"  # role: z
SPECIES = "Species"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("ringing_records.csv")
np.random.seed(42)
species = {
    # name: (mean wing, mean tarsus, mean mass, spread, count)
    "Great tit": (75.0, 20.5, 18.5, 1.0, 80),
    "Blue tit": (64.5, 16.8, 11.2, 0.8, 75),
    "Coal tit": (60.5, 16.2, 9.4, 0.7, 60),
}
frames = []
for name, (wing, tarsus, mass, spread, count) in species.items():
    size_factor = np.random.normal(0, 1, count)
    frames.append(
        pd.DataFrame(
            {
                WING: wing + spread * (2.2 * size_factor + np.random.normal(0, 1.4, count)),
                TARSUS: tarsus + spread * (0.45 * size_factor + np.random.normal(0, 0.35, count)),
                MASS: mass + spread * (0.7 * size_factor + np.random.normal(0, 0.55, count)),
                SPECIES: name,
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
axes = [WING, TARSUS, MASS]
lows = np.array([df[col].min() for col in axes])
highs = np.array([df[col].max() for col in axes])
pad = (highs - lows) * 0.04
lows, highs = lows - pad, highs + pad
ticks = [[t for t in breaks_extended(n=5)((lo, hi)) if lo <= t <= hi] for lo, hi in zip(lows, highs, strict=True)]

# Data coordinates to box coordinates in [-BOX, BOX]
cols = df[axes].to_numpy(dtype=float)
box_xyz = ((cols - lows) / (highs - lows) * 2 - 1) * BOX
px, py, depth = project(box_xyz[:, 0], box_xyz[:, 1], box_xyz[:, 2])
shadow_x, shadow_y, _ = project(box_xyz[:, 0], box_xyz[:, 1], -BOX[2])  # each point dropped onto the floor
points = df.assign(px=px, py=py, depth=depth, shadow_x=shadow_x, shadow_y=shadow_y)
near = (depth - np.nanmin(depth)) / (np.nanmax(depth) - np.nanmin(depth))
points["size"] = 2.4 + 1.6 * near
points = points.sort_values("depth")  # far points first, so near ones are drawn over them

# The back panes: the floor, and of each pair of side walls the one farther from the viewer
back_x = BOX[0] * min((-1, 1), key=lambda s: project(s * BOX[0], 0, 0)[2])
back_y = BOX[1] * min((-1, 1), key=lambda s: project(0, s * BOX[1], 0)[2])
front_x, front_y, floor_z = -back_x, -back_y, -BOX[2]
bx, by, bz = BOX
panes = [
    ("floor", [(-bx, -by, floor_z), (bx, -by, floor_z), (bx, by, floor_z), (-bx, by, floor_z)]),
    ("x wall", [(back_x, -by, -bz), (back_x, by, -bz), (back_x, by, bz), (back_x, -by, bz)]),
    ("y wall", [(-bx, back_y, -bz), (bx, back_y, -bz), (bx, back_y, bz), (-bx, back_y, bz)]),
]
pane_rows = []
for pane, corners in panes:
    for cx, cy, cz in corners:
        sx, sy, _ = project(cx, cy, cz)
        pane_rows.append({"pane": pane, "sx": sx, "sy": sy})
pane_df = pd.DataFrame(pane_rows)

# Grid lines across the back panes at every tick, in box coordinates
tick_box = [((np.array(t) - lo) / (hi - lo) * 2 - 1) * b for t, lo, hi, b in zip(ticks, lows, highs, BOX, strict=True)]
grid = []
for tx in tick_box[0]:
    grid += [((tx, -by, floor_z), (tx, by, floor_z)), ((tx, back_y, -bz), (tx, back_y, bz))]
for ty in tick_box[1]:
    grid += [((-bx, ty, floor_z), (bx, ty, floor_z)), ((back_x, ty, -bz), (back_x, ty, bz))]
for tz in tick_box[2]:
    grid += [((back_x, -by, tz), (back_x, by, tz)), ((-bx, back_y, tz), (bx, back_y, tz))]
grid_df = pd.DataFrame([(*project(*a)[:2], *project(*b)[:2]) for a, b in grid], columns=["x0", "y0", "x1", "y1"])

# Box edges: the outline of the back panes, plus the front floor edges that carry the tick labels
edges = [
    ((-bx, front_y, floor_z), (bx, front_y, floor_z)),
    ((front_x, -by, floor_z), (front_x, by, floor_z)),
    ((-bx, back_y, bz), (bx, back_y, bz)),
    ((back_x, -by, bz), (back_x, by, bz)),
    ((back_x, back_y, -bz), (back_x, back_y, bz)),
    ((back_x, front_y, -bz), (back_x, front_y, bz)),
    ((front_x, back_y, -bz), (front_x, back_y, bz)),
]
edge_df = pd.DataFrame([(*project(*a)[:2], *project(*b)[:2]) for a, b in edges], columns=["x0", "y0", "x1", "y1"])

# Tick labels and axis titles, set just outside the front floor edges and the left vertical edge
z_edge = min([(back_x, front_y), (front_x, back_y)], key=lambda c: project(c[0], c[1], 0)[0])
tick_spots = [
    [(pos, front_y * 1.2, floor_z) for pos in tick_box[0]],
    [(front_x * 1.16, pos, floor_z) for pos in tick_box[1]],
]
floor_labels = pd.DataFrame(
    [
        {"sx": project(*spot)[0], "sy": project(*spot)[1], "text": f"{val:g}"}
        for vals, spots in zip(ticks[:2], tick_spots, strict=True)
        for val, spot in zip(vals, spots, strict=True)
    ]
)
z_labels = pd.DataFrame(
    [
        {"sx": project(*z_edge, pos)[0] - 0.05, "sy": project(*z_edge, pos)[1], "text": f"{val:g}"}
        for val, pos in zip(ticks[2], tick_box[2], strict=True)
    ]
)
title_spots = [
    ((-bx, front_y * 1.42, floor_z), (bx, front_y * 1.42, floor_z)),
    ((front_x * 1.38, -by, floor_z), (front_x * 1.38, by, floor_z)),
    ((z_edge[0] * 1.32, z_edge[1] * 1.32, -bz), (z_edge[0] * 1.32, z_edge[1] * 1.32, bz)),
]
titles = []
for name, (a, b) in zip(axes, title_spots, strict=True):
    (ax0, ay0, _), (ax1, ay1, _) = project(*a), project(*b)
    angle = np.degrees(np.arctan2(ay1 - ay0, ax1 - ax0))
    angle = angle - 180 if angle > 90 else angle + 180 if angle < -90 else angle
    titles.append({"sx": (ax0 + ax1) / 2, "sy": (ay0 + ay1) / 2, "text": name, "angle": angle})
title_df = pd.DataFrame(titles)

groups = df[SPECIES].unique().tolist()
title = "scatter-3d · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    + geom_polygon(pane_df, aes(x="sx", y="sy", group="pane"), fill=INK, alpha=0.035, color="none")
    + geom_segment(grid_df, aes(x="x0", y="y0", xend="x1", yend="y1"), color=INK, alpha=0.14, size=0.35)
    + geom_segment(edge_df, aes(x="x0", y="y0", xend="x1", yend="y1"), color=INK_SOFT, alpha=0.7, size=0.55)
    + geom_point(points, aes(x="shadow_x", y="shadow_y"), color=INK, alpha=0.07, size=1.6, stroke=0)
    + geom_point(
        points, aes(x="px", y="py", fill=SPECIES, size="size"), shape="o", color=PAGE_BG, stroke=0.35, alpha=0.82
    )
    + geom_text(floor_labels, aes(x="sx", y="sy", label="text"), size=8, color=INK_SOFT)
    + geom_text(z_labels, aes(x="sx", y="sy", label="text"), size=8, color=INK_SOFT, ha="right")
    + geom_text(title_df, aes(x="sx", y="sy", label="text", angle="angle"), size=10, color=INK)
    + scale_fill_manual(
        values=IMPRINT_PALETTE, limits=groups, guide=guide_legend(override_aes={"size": 4.5, "alpha": 1})
    )
    + scale_size_identity()
    + coord_fixed(ratio=1)
    + labs(title=title, fill=SPECIES)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid=element_blank(),
        plot_title=element_text(size=12, color=INK, ha="center", weight="bold"),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        plot_margin=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
