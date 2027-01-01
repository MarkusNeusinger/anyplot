""" anyplot.ai
surface-basic: Basic 3D Surface Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    guide_colorbar,
    labs,
    scale_fill_gradientn,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp, fields stops: the surface facets fill the plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
AZIMUTH = np.radians(-52)  # rotation of the grid about the vertical axis
ELEVATION_ANGLE = np.radians(26)  # view angle above the floor plane
BOX_HEIGHT = 1.1  # height of the 3D box relative to its half-width


def project(u, v, w):
    """Screen x, screen y and depth (larger is farther) of box coordinates u, v in [-1, 1] and w in [0, BOX_HEIGHT]."""
    across = u * np.cos(AZIMUTH) - v * np.sin(AZIMUTH)
    into = u * np.sin(AZIMUTH) + v * np.cos(AZIMUTH)
    return np.broadcast_arrays(
        across,
        w * np.cos(ELEVATION_ANGLE) + into * np.sin(ELEVATION_ANGLE),
        into * np.cos(ELEVATION_ANGLE) - w * np.sin(ELEVATION_ANGLE),
    )


def to_box(value, lo, hi, scale=2.0, shift=-1.0):
    """Map a data value onto the box axis: [lo, hi] -> [shift, shift + scale]."""
    return shift + scale * (value - lo) / ((hi - lo) or 1.0)


def segments(u0, v0, w0, u1, v1, w1):
    """Screen-space segments between two sets of box points, as geom_segment data."""
    (x0, y0, _), (x1, y1, _) = project(u0, v0, w0), project(u1, v1, w1)
    return pd.DataFrame({"x0": x0.ravel(), "y0": y0.ravel(), "x1": x1.ravel(), "y1": y1.ravel()})


def labels_at(u, v, w, text, angle=0.0):
    """Screen-space text positions for box points, as geom_text data."""
    sx, sy, _ = project(u, v, w)
    return pd.DataFrame({"sx": sx.ravel(), "sy": sy.ravel(), "label": text, "angle": angle})


def floor_angle(u0, v0, u1, v1):
    """Screen angle in degrees of a floor edge, folded into [-90, 90] so text stays upright."""
    (x0, y0, _), (x1, y1, _) = project(u0, v0, 0), project(u1, v1, 0)
    return float((np.degrees(np.arctan2(y1 - y0, x1 - x0)) + 90) % 180 - 90)


# Columns: set these to your table's column names
EASTING = "Easting (km)"  # role: x
NORTHING = "Northing (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own grid, one row per (x, y) point, for example df = pd.read_csv("terrain.csv")
easting, northing = np.meshgrid(np.linspace(0, 20, 40), np.linspace(0, 16, 40))
elevation = (
    420
    + 900 * np.exp(-((easting - 6) ** 2 + (northing - 10) ** 2) / 18)
    + 620 * np.exp(-((easting - 14.5) ** 2 + (northing - 4.5) ** 2) / 11)
    - 240 * np.exp(-((easting - 13) ** 2 + (northing - 12) ** 2) / 9)
    + 45 * np.sin(easting / 2.2) * np.cos(northing / 3)
)
df = pd.DataFrame({EASTING: easting.ravel(), NORTHING: northing.ravel(), ELEVATION: elevation.ravel()})

# Plot: reads only df and the constants above
grid = df.pivot_table(index=NORTHING, columns=EASTING, values=ELEVATION)
xs = grid.columns.to_numpy(float)
ys = grid.index.to_numpy(float)
zs = grid.to_numpy(float)
x_lo, x_hi = xs.min(), xs.max()
y_lo, y_hi = ys.min(), ys.max()
z_lo, z_hi = np.nanmin(zs), np.nanmax(zs)

U, V = np.meshgrid(to_box(xs, x_lo, x_hi), to_box(ys, y_lo, y_hi))
W = to_box(zs, z_lo, z_hi, scale=BOX_HEIGHT, shift=0.0)
screen_x, screen_y, depth = project(U, V, W)

# One quadrilateral facet per grid cell, painted from the farthest to the nearest
rows, cols = np.meshgrid(np.arange(len(ys) - 1), np.arange(len(xs) - 1), indexing="ij")
corner_rows = np.stack([rows, rows, rows + 1, rows + 1], axis=-1).reshape(-1, 4)
corner_cols = np.stack([cols, cols + 1, cols + 1, cols], axis=-1).reshape(-1, 4)
cell_z = zs[corner_rows, corner_cols]
keep = ~np.isnan(cell_z).any(axis=1)
draw_order = np.argsort(np.argsort(-depth[corner_rows, corner_cols][keep].mean(axis=1)))
facets = pd.DataFrame(
    {
        "facet": np.repeat(draw_order, 4),
        "sx": screen_x[corner_rows, corner_cols][keep].ravel(),
        "sy": screen_y[corner_rows, corner_cols][keep].ravel(),
        ELEVATION: np.repeat(cell_z[keep].mean(axis=1), 4),
    }
)
# geom_polygon paints in the row order of its table, so sort the rows farthest first
facets = facets.sort_values("facet", kind="stable", ignore_index=True)

# Box frame: the front floor edges carry the x and y axes, the leftmost floor corner the z axis
x_edge_v = min((-1.0, 1.0), key=lambda v: project(0.0, v, 0.0)[2])
y_edge_u = min((-1.0, 1.0), key=lambda u: project(u, 0.0, 0.0)[2])
corner_u, corner_v = min(((u, v) for u in (-1.0, 1.0) for v in (-1.0, 1.0)), key=lambda c: project(*c, 0.0)[0])

x_breaks = [b for b in breaks_extended(n=5)((x_lo, x_hi)) if x_lo <= b <= x_hi]
y_breaks = [b for b in breaks_extended(n=5)((y_lo, y_hi)) if y_lo <= b <= y_hi]
z_breaks = [b for b in breaks_extended(n=5)((z_lo, z_hi)) if z_lo <= b <= z_hi]
xu = to_box(np.array(x_breaks), x_lo, x_hi)
yv = to_box(np.array(y_breaks), y_lo, y_hi)
zw = to_box(np.array(z_breaks), z_lo, z_hi, scale=BOX_HEIGHT, shift=0.0)

ones_x, ones_y = np.ones_like(xu), np.ones_like(yv)
floor_grid = pd.concat([segments(xu, -ones_x, 0, xu, ones_x, 0), segments(-ones_y, yv, 0, ones_y, yv, 0)])
frame = segments(
    np.array([-1, 1, 1, -1, corner_u]),
    np.array([-1, -1, 1, 1, corner_v]),
    0,
    np.array([1, 1, -1, -1, corner_u]),
    np.array([-1, 1, 1, -1, corner_v]),
    np.array([0, 0, 0, 0, BOX_HEIGHT]),
)
z_ticks = segments(corner_u, corner_v, zw, corner_u * 1.05, corner_v * 1.05, zw)
tick_labels = pd.concat(
    [
        labels_at(xu, x_edge_v * 1.14, 0, [f"{b:g}" for b in x_breaks]),
        labels_at(y_edge_u * 1.14, yv, 0, [f"{b:g}" for b in y_breaks]),
        labels_at(corner_u * 1.12, corner_v * 1.12, zw, [f"{b:,.0f}" for b in z_breaks]),
    ]
)
axis_titles = pd.concat(
    [
        labels_at(0, x_edge_v * 1.36, 0, [EASTING], floor_angle(-1, x_edge_v, 1, x_edge_v)),
        labels_at(y_edge_u * 1.36, 0, 0, [NORTHING], floor_angle(y_edge_u, -1, y_edge_u, 1)),
        labels_at(corner_u * 1.32, corner_v * 1.32, BOX_HEIGHT / 2, [ELEVATION], 90.0),
    ]
)

plot = (
    ggplot()
    + geom_segment(floor_grid, aes(x="x0", y="y0", xend="x1", yend="y1"), color=INK, alpha=0.15, size=0.4)
    + geom_segment(frame, aes(x="x0", y="y0", xend="x1", yend="y1"), color=INK_SOFT, size=0.5)
    + geom_segment(z_ticks, aes(x="x0", y="y0", xend="x1", yend="y1"), color=INK_SOFT, size=0.5)
    + geom_polygon(facets, aes(x="sx", y="sy", group="facet", fill=ELEVATION), color=PAGE_BG, size=0.08)
    + geom_text(tick_labels, aes(x="sx", y="sy", label="label"), color=INK_SOFT, size=8)
    + geom_text(axis_titles, aes(x="sx", y="sy", label="label", angle="angle"), color=INK, size=10)
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_FIELDS],
        values=[p for p, _ in SEQ_FIELDS],
        breaks=z_breaks,
        labels=[f"{b:,.0f}" for b in z_breaks],
        guide=guide_colorbar(nbin=200),
    )
    + coord_fixed(ratio=1)
    + labs(title="surface-basic · python · plotnine · anyplot.ai", fill=ELEVATION)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=12, ha="center"),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(color=INK, size=9),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_key_height=110,
        legend_key_width=14,
        plot_margin=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
