"""anyplot.ai
contour-3d: 3D Contour Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    guide_colorbar,
    labs,
    layer_tooltips,
    scale_alpha_identity,
    scale_color_identity,
    scale_fill_gradientn,
    scale_size_identity,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: imprint_div for the fields, red - page color - blue
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")]

# Constants
CONTOUR_LEVELS = 12  # regular-interval level curves across the height range
MAX_CELLS = 60  # a finer grid is thinned evenly to this many cells a side
AZIMUTH, ELEVATION = math.radians(-45), math.radians(42)  # parallel view, viewer between +x and -y
SLIVER = 0.02  # screen units, the hairline width of a level-curve piece
SX, SY = "screen_x", "screen_y"  # projected coordinates, drawn on a fixed 1:1 plane

# Columns: set these to your table's column names
X_COORD = "Easting (km)"  # role: x
Y_COORD = "Northing (km)"  # role: y
HEIGHT = "Elevation (km)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("surface.csv")
grid = np.linspace(-3, 3, 45)
X, Y = np.meshgrid(grid, grid)
Z = (
    1.5 * np.exp(-((X - 1) ** 2 + (Y - 1) ** 2))
    + 1.0 * np.exp(-((X + 1) ** 2 + (Y + 1) ** 2))
    - 0.8 * np.exp(-((X + 1) ** 2 + (Y - 1) ** 2))
    + 0.03 * (X**2 - Y**2)
)
df = pd.DataFrame({X_COORD: X.ravel(), Y_COORD: Y.ravel(), HEIGHT: Z.ravel()})

# Plot: reads only df and the constants above
surface = (
    df.dropna(subset=[X_COORD, Y_COORD])
    .pivot(index=Y_COORD, columns=X_COORD, values=HEIGHT)
    .sort_index()
    .sort_index(axis=1)
)
rows = np.unique(np.linspace(0, len(surface.index) - 1, min(len(surface.index), MAX_CELLS + 1)).round().astype(int))
cols = np.unique(np.linspace(0, len(surface.columns) - 1, min(len(surface.columns), MAX_CELLS + 1)).round().astype(int))
xs, ys = surface.columns.to_numpy(float)[cols], surface.index.to_numpy(float)[rows]
zg = surface.to_numpy(float)[np.ix_(rows, cols)]

x_lo, x_hi, y_lo, y_hi = xs.min(), xs.max(), ys.min(), ys.max()
z_lo, z_hi = np.nanmin(zg), np.nanmax(zg)
z_span = max(abs(z_lo), abs(z_hi))  # the diverging ramp is centred on 0
z_stretch = 1.0 * (x_hi - x_lo) / (z_hi - z_lo)  # height of the z axis: as tall as the base is wide
levels = np.linspace(z_lo, z_hi, CONTOUR_LEVELS + 2)[1:-1]


def project(x, y, z):
    """Parallel projection onto the screen plane: x to the right, depth lifts the far side."""
    right = -math.sin(AZIMUTH) * x + math.cos(AZIMUTH) * y
    far = -math.cos(AZIMUTH) * x - math.sin(AZIMUTH) * y
    return right, far * math.sin(ELEVATION) + (z - z_lo) * z_stretch * math.cos(ELEVATION)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[n : n + 2], 16) * (1 - share) + int(c1[n : n + 2], 16) * share):02X}" for n in (1, 3, 5)
    )


def nice_ticks(lo, hi, target=5):
    """Multiples of a 1-2-5 step that fall inside the range."""
    raw = (hi - lo) / target
    step = next(
        m * 10 ** math.floor(math.log10(raw)) for m in (1, 2, 5, 10) if m * 10 ** math.floor(math.log10(raw)) >= raw
    )
    return np.arange(math.ceil(lo / step - 1e-9), math.floor(hi / step + 1e-9) + 1) * step


# Surface cells and level-curve pieces, far to near: a nearer cell paints over what lies behind it
cells = sorted(
    ((i, j) for i in range(len(ys) - 1) for j in range(len(xs) - 1)),
    key=lambda c: (ys[c[0]] + ys[c[0] + 1]) - (xs[c[1]] + xs[c[1] + 1]),
    reverse=True,
)
records = []
piece = 0  # one polygon per surface cell and per level-curve piece, in drawing order
for i, j in cells:
    cx = [xs[j], xs[j + 1], xs[j + 1], xs[j]]
    cy = [ys[i], ys[i], ys[i + 1], ys[i + 1]]
    cz = [zg[i, j], zg[i, j + 1], zg[i + 1, j + 1], zg[i + 1, j]]
    if not np.isfinite(cz).all():
        continue
    ramp_hex = ramp_color(DIV_FIELDS, (np.mean(cz) + z_span) / (2 * z_span))  # edge matches the cell fill
    piece += 1
    for px, py, pz in zip(cx, cy, cz, strict=True):
        records.append((piece, px, py, pz, np.mean(cx), np.mean(cy), np.mean(cz), ramp_hex, 0.4, 1.0, 0))
    for level in levels[(levels > min(cz)) & (levels <= max(cz))]:
        cuts = []
        for a, b in zip(range(4), (1, 2, 3, 0), strict=True):
            if (cz[a] < level) != (cz[b] < level):
                s = (level - cz[a]) / (cz[b] - cz[a])
                cuts.append((cx[a] + s * (cx[b] - cx[a]), cy[a] + s * (cy[b] - cy[a])))
        for (ax, ay), (bx, by) in zip(cuts[::2], cuts[1::2], strict=True):
            piece += 1
            for px, py, sliver in ((ax, ay, 0), (bx, by, 0), (bx, by, SLIVER), (ax, ay, SLIVER)):
                records.append((piece, px, py, level, (ax + bx) / 2, (ay + by) / 2, level, INK, 0.5, 1.0, sliver))

mesh = pd.DataFrame(
    records, columns=["piece", "wx", "wy", "wz", X_COORD, Y_COORD, HEIGHT, "edge", "edge_size", "fill_alpha", "sliver"]
)
mesh[SX], mesh[SY] = project(mesh["wx"], mesh["wy"], mesh["wz"])
mesh["shade"] = mesh[HEIGHT]  # numeric, drives the fill and the color bar
for col in (X_COORD, Y_COORD, HEIGHT):  # hover shows two decimals
    mesh[col] = [f"{v:.2f}" for v in mesh[col]]
mesh[SY] += mesh["sliver"]  # a level-curve piece is a hairline sliver, so its outline has no spiked joins

# Axes: base outline at the lowest height, z axis at the left corner, ticks and names beside their own edge
xt, yt, zt = nice_ticks(x_lo, x_hi), nice_ticks(y_lo, y_hi), nice_ticks(z_lo, z_hi)
corners = [(x_lo, y_lo), (x_hi, y_lo), (x_hi, y_hi), (x_lo, y_hi)]
lines = [(*corners[k], z_lo, *corners[(k + 1) % 4], z_lo) for k in range(4)] + [(x_lo, y_lo, z_lo, x_lo, y_lo, z_hi)]
tick_len, tick_gap, name_gap = 0.15, 0.55, 1.25
slope = math.sin(ELEVATION)
x_out = np.array([-slope, -1.0]) / math.hypot(slope, 1)  # outward from the front left edge
y_out = np.array([slope, -1.0]) / math.hypot(slope, 1)  # outward from the front right edge
z_out = np.array([-1.0, 0.0])  # outward from the z axis
ticks, tick_labels = [], []
# each axis: tick values, how a value becomes a world point on its edge, outward direction, label alignment
axes = (
    (xt, lambda v: (v, y_lo, z_lo), x_out, 0.5),
    (yt, lambda v: (x_hi, v, z_lo), y_out, 0.5),
    (zt, lambda v: (x_lo, y_lo, v), z_out, 1.0),
)
for values, world, out, hjust in axes:
    for v in values:
        sx, sy = project(*world(v))
        ticks.append((sx, sy, sx + out[0] * tick_len, sy + out[1] * tick_len))
        tick_labels.append((sx + out[0] * tick_gap, sy + out[1] * tick_gap, f"{v:g}", hjust))
axis_segments = pd.DataFrame(
    [(*project(a, b, c), *project(d, e, f)) for a, b, c, d, e, f in lines] + ticks, columns=[SX, SY, "end_x", "end_y"]
)

mid_x, mid_y, mid_z = (x_lo + x_hi) / 2, (y_lo + y_hi) / 2, (z_lo + z_hi) / 2
name_pos = [
    (*project(mid_x, y_lo, z_lo), x_out, X_COORD, -math.degrees(math.atan2(slope, 1))),
    (*project(x_hi, mid_y, z_lo), y_out, Y_COORD, math.degrees(math.atan2(slope, 1))),
    (*project(x_lo, y_lo, mid_z), z_out, HEIGHT, 90.0),
]
names = pd.DataFrame(
    [(sx + out[0] * name_gap, sy + out[1] * name_gap, label, angle) for sx, sy, out, label, angle in name_pos],
    columns=[SX, SY, "label", "angle"],
)
tick_text = pd.DataFrame(tick_labels, columns=[SX, SY, "label", "hjust"])

# Frame the drawing: the fixed 1:1 plane is cropped to everything drawn plus a margin
pad = 0.3
all_x = np.concatenate([mesh[SX], axis_segments[SX], axis_segments["end_x"], names[SX], tick_text[SX]])
all_y = np.concatenate([mesh[SY], axis_segments[SY], axis_segments["end_y"], names[SY], tick_text[SY]])
x_view, y_view = (all_x.min() - pad, all_x.max() + pad), (all_y.min() - pad, all_y.max() + pad)

hover = (
    layer_tooltips().title("Hover").line(f"x|@{{{X_COORD}}}").line(f"y|@{{{Y_COORD}}}").line(f"height|@{{{HEIGHT}}}")
)

plot = (
    ggplot()
    + geom_segment(
        data=axis_segments,
        mapping=aes(x=SX, y=SY, xend="end_x", yend="end_y"),
        color=INK_SOFT,
        size=0.5,
        tooltips="none",
    )
    + geom_polygon(
        data=mesh,
        mapping=aes(x=SX, y=SY, group="piece", fill="shade", color="edge", size="edge_size", alpha="fill_alpha"),
        tooltips=hover,
    )
    + geom_text(data=tick_text, mapping=aes(x=SX, y=SY, label="label", hjust="hjust"), color=INK_SOFT, size=5)
    + geom_text(data=names, mapping=aes(x=SX, y=SY, label="label", angle="angle"), color=INK, size=6)
    + scale_color_identity()
    + scale_size_identity()
    + scale_alpha_identity()
    + scale_fill_gradientn(
        colors=[hex_ for _, hex_ in DIV_FIELDS],
        limits=(-z_span, z_span),
        name=HEIGHT,
        guide=guide_colorbar(barwidth=260, barheight=14),
    )
    + coord_fixed(ratio=1, xlim=x_view, ylim=y_view)
    + labs(title="contour-3d · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        axis_tooltip=element_blank(),
        plot_title=element_text(color=INK, size=16),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=12),
    )
)
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
