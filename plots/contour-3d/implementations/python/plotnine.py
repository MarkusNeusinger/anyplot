""" anyplot.ai
contour-3d: 3D Contour Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-21
"""

import os

import contourpy
import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_segment,
    geom_text,
    ggplot,
    guide_colorbar,
    labs,
    scale_color_gradientn,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp, marks stops: the level curves are lines on the page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
VIEW_TURN = np.radians(38)  # rotation of the grid about the vertical axis
VIEW_TILT = np.radians(24)  # view angle above the floor plane
BOX_HEIGHT = 1.0  # height of the 3D box relative to its half-width


def screen(u, v, w):
    """Screen x and y of box coordinates u, v in [-1, 1] and w in [0, BOX_HEIGHT]."""
    into = u * np.sin(VIEW_TURN) + v * np.cos(VIEW_TURN)
    return u * np.cos(VIEW_TURN) - v * np.sin(VIEW_TURN), w * np.cos(VIEW_TILT) + into * np.sin(VIEW_TILT)


def rescale(value, lo, hi, span=2.0, start=-1.0):
    """Map [lo, hi] onto [start, start + span]."""
    return start + span * (np.asarray(value, dtype=float) - lo) / ((hi - lo) or 1.0)


# Columns: set these to your table's column names
EASTING = "Easting (km)"  # role: x
NORTHING = "Northing (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
east, north = np.meshgrid(np.linspace(0, 8, 40), np.linspace(0, 6, 40))
relief = (
    1150 * np.exp(-((east - 2.6) ** 2 + (north - 3.9) ** 2) / 2.2)
    + 780 * np.exp(-((east - 5.8) ** 2) / 1.6 - (north - 2.0) ** 2 / 2.6)
    - 320 * np.exp(-((east - 5.2) ** 2 + (north - 4.9) ** 2) / 0.9)
    + 45 * east
    + 120 * np.sin(east * 0.9) * np.cos(north * 1.1)
)
df = pd.DataFrame({EASTING: east.ravel(), NORTHING: north.ravel(), ELEVATION: 900 + relief.ravel()})

# Plot: reads only df and the constants above
grid = df.pivot_table(index=NORTHING, columns=EASTING, values=ELEVATION, sort=True)
xs, ys = grid.columns.to_numpy(float), grid.index.to_numpy(float)
heights = np.ma.masked_invalid(grid.to_numpy(float))
x_lo, x_hi, y_lo, y_hi = xs.min(), xs.max(), ys.min(), ys.max()
z_lo, z_hi = float(heights.min()), float(heights.max())

levels = np.asarray(breaks_extended(n=14)((z_lo, z_hi)), dtype=float)
levels = levels[(levels > z_lo) & (levels < z_hi)]
z_ticks = np.asarray(breaks_extended(n=5)((z_lo, z_hi)), dtype=float)
z_ticks = z_ticks[(z_ticks >= z_lo + 0.05 * (z_hi - z_lo)) & (z_ticks <= z_hi)]  # clear of the floor labels
x_ticks = np.asarray(breaks_extended(n=5)((x_lo, x_hi)), dtype=float)
x_ticks = x_ticks[(x_ticks >= x_lo) & (x_ticks <= x_hi)]
y_ticks = np.asarray(breaks_extended(n=5)((y_lo, y_hi)), dtype=float)
y_ticks = y_ticks[(y_ticks >= y_lo) & (y_ticks <= y_hi)]

# Level curves from contourpy, each kept as a path at its own height and once more on the floor
tracer = contourpy.contour_generator(x=xs, y=ys, z=heights, line_type="Separate")
lifted, floor = [], []
for level in levels:
    for k, path in enumerate(tracer.lines(level)):
        u, v = rescale(path[:, 0], x_lo, x_hi), rescale(path[:, 1], y_lo, y_hi)
        w = rescale(np.full(len(path), level), z_lo, z_hi, BOX_HEIGHT, 0.0)
        for target, lift in ((lifted, w), (floor, 0 * w)):
            sx, sy = screen(u, v, lift)
            target.append(pd.DataFrame({"sx": sx, "sy": sy, "level": level, "id": f"{level}-{k}"}))
lifted, floor = pd.concat(lifted, ignore_index=True), pd.concat(floor, ignore_index=True)

# Wireframe of the surface: one path per grid row and per grid column
gu, gv = np.meshgrid(rescale(xs, x_lo, x_hi), rescale(ys, y_lo, y_hi))
gw = np.ma.filled(rescale(heights, z_lo, z_hi, BOX_HEIGHT, 0.0), np.nan)
wx, wy = screen(gu, gv, gw)
mesh = pd.concat(
    [
        pd.DataFrame({"sx": wx.ravel(), "sy": wy.ravel(), "id": np.repeat(np.arange(wx.shape[0]), wx.shape[1])}),
        pd.DataFrame(
            {"sx": wx.T.ravel(), "sy": wy.T.ravel(), "id": -1 - np.repeat(np.arange(wx.shape[1]), wx.shape[0])}
        ),
    ]
).dropna()

# Box: floor outline, back walls with height gridlines, and the vertical axis at the left corner
tz = rescale(z_ticks, z_lo, z_hi, BOX_HEIGHT, 0.0)
box_pts = [
    ((-1, -1, 0), (1, -1, 0)),
    ((1, -1, 0), (1, 1, 0)),
    ((1, 1, 0), (-1, 1, 0)),
    ((-1, 1, 0), (-1, -1, 0)),
    ((-1, 1, 0), (-1, 1, BOX_HEIGHT)),
    ((1, 1, 0), (1, 1, BOX_HEIGHT)),
    ((1, -1, 0), (1, -1, BOX_HEIGHT)),
]
box_pts += [((-1, 1, h), (1, 1, h)) for h in tz] + [((1, 1, h), (1, -1, h)) for h in tz]
starts, ends = np.array([a for a, _ in box_pts], float), np.array([b for _, b in box_pts], float)
(bx0, by0), (bx1, by1) = screen(*starts.T), screen(*ends.T)
box = pd.DataFrame({"x0": bx0, "y0": by0, "x1": bx1, "y1": by1, "edge": [i < 7 for i in range(len(box_pts))]})

# Tick labels just outside the front floor edges and left of the vertical axis
pad = 0.13
tu = np.concatenate([rescale(x_ticks, x_lo, x_hi), np.full(len(y_ticks), -1 - pad)])
tv = np.concatenate([np.full(len(x_ticks), -1 - pad), rescale(y_ticks, y_lo, y_hi)])
fx, fy = screen(tu, tv, 0)
floor_ticks = pd.DataFrame({"sx": fx, "sy": fy, "label": [f"{t:g}" for t in [*x_ticks, *y_ticks]]})
hx, hy = screen(-1.0, 1.0, tz)
height_ticks = pd.DataFrame({"sx": hx - 0.08, "sy": hy, "label": [f"{t:g}" for t in z_ticks]})

# Axis titles along their edges, angled with the projected edge
(ex0, ey0), (ex1, ey1) = (
    screen(np.array([-1.0, -1.0]), np.array([-1.0, -1.0]), 0),
    screen(np.array([1.0, -1.0]), np.array([-1.0, 1.0]), 0),
)
edge_angles = np.degrees(np.arctan2(ey1 - ey0, ex1 - ex0))
edge_angles = (edge_angles + 90) % 180 - 90
(tx, ty) = screen(np.array([0.0, -1 - 3.3 * pad]), np.array([-1 - 3.3 * pad, 0.0]), 0)
(zx, zy) = screen(-1.0, 1.0, BOX_HEIGHT / 2)
titles = pd.DataFrame(
    {"sx": [*tx, zx - 0.3], "sy": [*ty, zy], "label": [EASTING, NORTHING, ELEVATION], "angle": [*edge_angles, 90.0]}
)

title = "Alpine Terrain Elevation · contour-3d · python · plotnine · anyplot.ai"
plot = (
    ggplot()
    + geom_segment(box[~box["edge"]], aes(x="x0", y="y0", xend="x1", yend="y1"), color=INK, alpha=0.15, size=0.35)
    + geom_segment(box[box["edge"]], aes(x="x0", y="y0", xend="x1", yend="y1"), color=INK_SOFT, size=0.5)
    + geom_path(floor, aes(x="sx", y="sy", group="id", color="level"), size=0.45)
    + geom_path(mesh, aes(x="sx", y="sy", group="id"), color=INK, alpha=0.13, size=0.25)
    + geom_path(lifted, aes(x="sx", y="sy", group="id", color="level"), size=1.15, lineend="round")
    + geom_text(floor_ticks, aes(x="sx", y="sy", label="label"), color=INK_SOFT, size=8, va="top")
    + geom_text(height_ticks, aes(x="sx", y="sy", label="label"), color=INK_SOFT, size=8, ha="right")
    + geom_text(titles, aes(x="sx", y="sy", label="label", angle="angle"), color=INK, size=10)
    + scale_color_gradientn(
        colors=[c for _, c in SEQ_MARKS],
        values=[p for p, _ in SEQ_MARKS],
        limits=(levels.min(), levels.max()),
        breaks=levels[::2].tolist(),
        name=ELEVATION,
        guide=guide_colorbar(nbin=200),
    )
    + coord_fixed(ratio=1)
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=round(12 * 67 / len(title)), ha="center", margin={"b": 6}),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(color=INK, size=9, margin={"b": 8}),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_key_height=110,
        legend_key_width=14,
        plot_margin=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
