"""anyplot.ai
surface-basic: Basic 3D Surface Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint diverging midpoint is theme-adaptive
DIV_MID = "#FAF8F1" if THEME == "light" else "#1A1A17"

# Constants
ELEVATION = 25  # view elevation in degrees
AZIMUTH = 45  # view azimuth in degrees
BOX_XY = 3.0  # half-width of the box base in view units; x and y are scaled to fill it
BOX_Z = 1.0  # half-height of the box in view units; z is scaled to fill it
AXIS_GAP = 0.35  # distance of each axis line from the box
TICK_LEN = 0.14  # tick length in view units
LABEL_GAP = 0.45  # distance of tick labels from their axis line
TITLE_GAP = 1.05  # distance of axis names from their axis line
PAD = 0.35  # empty margin around everything drawn

# Columns: set these to your table's column names
X = "x"  # role: x
Y = "y"  # role: y
Z = "z"  # role: z

# Data: replace this block with your own grid, for example df = pd.read_csv("surface.csv") with one row per (x, y) point
n_points = 40
axis_values = np.linspace(-3, 3, n_points)
grid_x, grid_y = np.meshgrid(axis_values, axis_values)
df = pd.DataFrame({X: grid_x.ravel(), Y: grid_y.ravel(), Z: (np.sin(grid_x) * np.cos(grid_y)).ravel()})

# Plot: reads only df and the constants above
surface = df.pivot(index=Y, columns=X, values=Z)
x_values = surface.columns.to_numpy()
y_values = surface.index.to_numpy()
X_grid, Y_grid = np.meshgrid(x_values, y_values)
Z_grid = surface.to_numpy()
n_y, n_x = Z_grid.shape

# Each column spans its own range, scaled into the same box so any table fills the view
ranges = {c: (df[c].min(), df[c].max()) for c in (X, Y, Z)}
half_box = {X: BOX_XY, Y: BOX_XY, Z: BOX_Z}

elev_rad = np.radians(ELEVATION)
azim_rad = np.radians(AZIMUTH)


def to_box(values, column):
    lo, hi = ranges[column]
    return (values - (lo + hi) / 2) / (hi - lo) * 2 * half_box[column]


def project(px, py, pz):
    """3D box coordinates to screen x, screen y and depth (larger is farther)."""
    depth = px * np.sin(azim_rad) + py * np.cos(azim_rad)
    return px * np.cos(azim_rad) - py * np.sin(azim_rad), depth * np.sin(elev_rad) + pz * np.cos(elev_rad), depth


def nice_ticks(lo, hi, count):
    """Round tick values covering [lo, hi], about count of them."""
    raw = (hi - lo) / count
    magnitude = 10 ** np.floor(np.log10(raw))
    step = next(m for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw) * magnitude
    return np.round(np.arange(np.floor(lo / step + 1e-2), np.ceil(hi / step - 1e-2) + 1) * step, 10)


X_proj, Z_proj, depth_grid = project(to_box(X_grid, X), to_box(Y_grid, Y), to_box(Z_grid, Z))

# Build quads with painter's algorithm (back-to-front depth sort)
quads = []
for i in range(n_y - 1):
    for j in range(n_x - 1):
        cell = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        corners_x = [X_proj[a, b] for a, b in cell]
        corners_y = [Z_proj[a, b] for a, b in cell]
        cell_values = [np.mean([grid[a, b] for a, b in cell]) for grid in (X_grid, Y_grid, Z_grid)]
        depth = np.mean([depth_grid[a, b] for a, b in cell])
        quads.append((depth, corners_x, corners_y, cell_values))

quads.sort(key=lambda q: q[0], reverse=True)

POLY_X, POLY_Y, GROUP = "x_projected", "z_projected", "quad"
HOVER_X, HOVER_Y, HOVER_Z = "hover_x", "hover_y", "hover_z"  # the cell's values as text with two decimals
poly_data = []
for group_id, (_, corners_x, corners_y, (cell_x, cell_y, cell_z)) in enumerate(quads):
    for cx, cy in zip(corners_x, corners_y, strict=True):
        poly_data.append(
            {
                POLY_X: cx,
                POLY_Y: cy,
                Z: cell_z,
                HOVER_X: f"{cell_x:.2f}",
                HOVER_Y: f"{cell_y:.2f}",
                HOVER_Z: f"{cell_z:.2f}",
                GROUP: group_id,
            }
        )

poly_df = pd.DataFrame(poly_data)

# Axes of the box: x along the front right edge, y along the front left edge, z up the left corner.
# Each entry: column, position of the axis line for a coordinate t along it, direction pointing away from the box, tick count
axes = [
    (X, lambda t: (t, np.full_like(t, -BOX_XY - AXIS_GAP), np.full_like(t, -BOX_Z)), (0, -1, 0), 6),
    (Y, lambda t: (np.full_like(t, -BOX_XY - AXIS_GAP), t, np.full_like(t, -BOX_Z)), (-1, 0, 0), 6),
    (Z, lambda t: (np.full_like(t, -BOX_XY - AXIS_GAP), np.full_like(t, BOX_XY + AXIS_GAP), t), (-1, 1, 0), 4),
]
SX0, SY0, SX1, SY1, LX, LY, LABEL = "x0", "y0", "x1", "y1", "lx", "ly", "label"
segments, tick_labels, axis_names = [], [], []
for column, position, away, tick_count in axes:
    lo, hi = ranges[column]
    ticks = nice_ticks(lo, hi, tick_count)
    tick_t = to_box(ticks, column)
    dx, dy, _ = project(*away)
    norm = np.hypot(dx, dy)
    dx, dy = dx / norm, dy / norm
    line_x, line_y, _ = project(*position(np.array([tick_t.min(), tick_t.max()])))
    segments.append({SX0: line_x[0], SY0: line_y[0], SX1: line_x[1], SY1: line_y[1]})
    for value, t in zip(ticks, tick_t, strict=True):
        tx, ty, _ = (float(v[0]) for v in project(*position(np.array([t]))))
        segments.append({SX0: tx, SY0: ty, SX1: tx + TICK_LEN * dx, SY1: ty + TICK_LEN * dy})
        tick_labels.append({LX: tx + LABEL_GAP * dx, LY: ty + LABEL_GAP * dy, LABEL: f"{value:g}"})
    mx, my, _ = (float(v[0]) for v in project(*position(np.array([0.0]))))
    axis_names.append({LX: mx + TITLE_GAP * dx, LY: my + TITLE_GAP * dy, LABEL: column})

segment_df = pd.DataFrame(segments)
tick_df = pd.DataFrame(tick_labels)
name_df = pd.DataFrame(axis_names)

all_x = np.concatenate([poly_df[POLY_X], segment_df[SX1], tick_df[LX], name_df[LX]])
all_y = np.concatenate([poly_df[POLY_Y], segment_df[SY1], tick_df[LY], name_df[LY]])

# Imprint diverging colormap: matte-red (negative) → neutral midpoint → blue (positive)
plot = (
    ggplot()
    + geom_polygon(
        aes(x=POLY_X, y=POLY_Y, group=GROUP, fill=Z),
        data=poly_df,
        color=INK_SOFT,
        size=0.15,
        alpha=1.0,
        tooltips=layer_tooltips().line(f"{X}|@{HOVER_X}").line(f"{Y}|@{HOVER_Y}").line(f"{Z}|@{HOVER_Z}"),
    )
    + geom_segment(aes(x=SX0, y=SY0, xend=SX1, yend=SY1), data=segment_df, color=INK_SOFT, size=0.6, tooltips="none")
    + geom_text(aes(x=LX, y=LY, label=LABEL), data=tick_df, color=INK_SOFT, size=5.5, tooltips="none")
    + geom_text(aes(x=LX, y=LY, label=LABEL), data=name_df, color=INK, size=7.5, fontface="bold", tooltips="none")
    + scale_fill_gradient2(low="#AE3030", mid=DIV_MID, high="#4467A3", midpoint=0, name=Z)
    + scale_x_continuous(limits=[all_x.min() - PAD, all_x.max() + PAD], expand=[0, 0])
    + scale_y_continuous(limits=[all_y.min() - PAD, all_y.max() + PAD], expand=[0, 0])
    + labs(title="surface-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        panel_grid=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        axis_tooltip=element_blank(),
    )
    + ggsize(800, 450)
)

# scale=4 → 3200×1800 px (landscape, per canvas contract)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
