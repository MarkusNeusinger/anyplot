""" anyplot.ai
wireframe-3d-basic: Basic 3D Wireframe Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_alpha_continuous,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series

# Constants
# Camera: orthographic projection at elevation 30 deg / azimuth 45 deg, per spec.
# plotnine has no 3D grammar, so the mesh is projected to 2D screen coordinates
# ourselves (the same technique any static 3D renderer uses under the hood),
# then drawn with plotnine's own geom_segment / geom_text.
elev = np.radians(30)
azim = np.radians(45)
view_dir = np.array([np.cos(elev) * np.cos(azim), np.cos(elev) * np.sin(azim), np.sin(elev)])
# Right-handed system seen from above: screen-right points along (-X, +Y), so the
# grid point X = +max, Y = -max lands at the left corner and X = -max, Y = +max at
# the right corner, with X = +max, Y = +max at the front corner.
right_axis = np.cross([0.0, 0.0, 1.0], view_dir)
right_axis /= np.linalg.norm(right_axis)
up_axis = np.cross(view_dir, right_axis)
Z_LIFT = 1.8  # visual height exaggeration so the shallow displacement reads clearly


def project(x, y, z):
    """Orthographic screen coordinates (right, up) of world points."""
    px = x * right_axis[0] + y * right_axis[1] + z * Z_LIFT * right_axis[2]
    py = x * up_axis[0] + y * up_axis[1] + z * Z_LIFT * up_axis[2]
    return px, py


def depth(x, y, z):
    """Distance along the view direction: larger means closer to the viewer.
    Drives the painter's-algorithm draw order and the depth-based alpha."""
    return x * view_dir[0] + y * view_dir[1] + z * Z_LIFT * view_dir[2]


# Columns: set these to your table's column names
X = "X (cm)"  # role: x
Y = "Y (cm)"  # role: y
Z = "Z (mm)"  # role: z
# Screen-space columns derived below the Data block
SX = "sx"  # role: extra
SY = "sy"  # role: extra
SX_END = "sx_end"  # role: extra
SY_END = "sy_end"  # role: extra
DEPTH = "depth"  # role: extra
LABEL = "label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("surface.csv")
# Circular drumhead vibration mode on a 21x21 grid: z = sin(sqrt(x^2 + y^2)), one row per grid point
grid_axis = np.linspace(-6, 6, 21)
mesh_x, mesh_y = np.meshgrid(grid_axis, grid_axis)
df = pd.DataFrame({X: mesh_x.ravel(), Y: mesh_y.ravel(), Z: np.sin(np.hypot(mesh_x, mesh_y)).ravel()})

# Plot: reads only df and the constants above
x_vals = np.sort(df[X].unique())
y_vals = np.sort(df[Y].unique())
grid_x, grid_y = np.meshgrid(x_vals, y_vals)
grid_z = df.pivot(index=Y, columns=X, values=Z).to_numpy()
x_lo, x_hi = x_vals.min(), x_vals.max()
y_lo, y_hi = y_vals.min(), y_vals.max()
span = max(x_hi - x_lo, y_hi - y_lo)
z_lo, z_hi = np.floor(np.nanmin(grid_z)), np.ceil(np.nanmax(grid_z))
floor_z = np.nanmin(grid_z) - 0.3
ceil_z = np.nanmax(grid_z) + 0.3

grid_px, grid_py = project(grid_x, grid_y, grid_z)
grid_depth = depth(grid_x, grid_y, grid_z)

# Wireframe mesh as individual edges (rows and columns of the grid), so each
# edge carries its own depth-based alpha: far-side edges fade, near-side edges
# stay opaque, approximating hidden-line suppression without a depth buffer.
edge_slices = [
    ((slice(None), slice(None, -1)), (slice(None), slice(1, None))),
    ((slice(None, -1), slice(None)), (slice(1, None), slice(None))),
]
mesh_edges = pd.concat(
    [
        pd.DataFrame(
            {
                SX: grid_px[a].ravel(),
                SY: grid_py[a].ravel(),
                SX_END: grid_px[b].ravel(),
                SY_END: grid_py[b].ravel(),
                DEPTH: (grid_depth[a] + grid_depth[b]).ravel() / 2,
            }
        )
        for a, b in edge_slices
    ],
    ignore_index=True,
)
# Back-to-front, so nearer (higher-alpha) edges paint over farther ones.
mesh_edges = mesh_edges.sort_values(DEPTH, ignore_index=True)

# Axis frame, padded off the mesh: the left front edge is the Y axis (Y rising from
# the left corner to the front corner), the right front edge is the X axis (X falling
# from the front corner to the right corner), and the Z axis stands at the right
# corner, clear of the mesh silhouette.
pad = 0.1 * span
fx_hi, fx_lo, fy_hi, fy_lo = x_hi + pad, x_lo - pad, y_hi + pad, y_lo - pad
corner_start = [(fx_hi, fy_lo, floor_z), (fx_hi, fy_hi, floor_z), (fx_lo, fy_hi, floor_z)]
corner_end = [(fx_hi, fy_hi, floor_z), (fx_lo, fy_hi, floor_z), (fx_lo, fy_hi, ceil_z)]
axis_start = project(*(np.array(corner_start).T))
axis_end = project(*(np.array(corner_end).T))
axis_lines = pd.DataFrame({SX: axis_start[0], SY: axis_start[1], SX_END: axis_end[0], SY_END: axis_end[1]})

# Tick labels of X and Y sit beside the floor edges, pushed out from the mesh
x_ticks = np.linspace(x_lo, x_hi, 5)
y_ticks = np.linspace(y_lo, y_hi, 5)
tick_px_x, tick_py_x = project(x_ticks, np.full(5, fy_hi + 0.1 * span), np.full(5, floor_z))
tick_px_y, tick_py_y = project(np.full(5, fx_hi + 0.1 * span), y_ticks, np.full(5, floor_z))
ticks = pd.DataFrame(
    {
        SX: np.concatenate([tick_px_x, tick_px_y]),
        SY: np.concatenate([tick_py_x, tick_py_y]),
        LABEL: [f"{v:g}" for v in np.concatenate([x_ticks, y_ticks])],
    }
)

# Z ticks sit on the vertical axis line itself; a short leader segment (tick
# mark) connects each label back to the axis so it reads as part of the Z axis.
z_ticks_at = np.linspace(z_lo, z_hi, 3)
z_axis_px, z_axis_py = project(fx_lo, fy_hi, z_ticks_at)
leader = 0.04 * span
z_ticks = pd.DataFrame({SX: z_axis_px + leader + 0.015 * span, SY: z_axis_py, LABEL: [f"{v:g}" for v in z_ticks_at]})
z_tick_leaders = pd.DataFrame({SX: z_axis_px, SY: z_axis_py, SX_END: z_axis_px + leader, SY_END: z_axis_py})

axis_label_px, axis_label_py = project(
    np.array([fx_hi + 0.3 * span, x_lo - 0.1 * span, fx_lo]),
    np.array([y_lo - 0.1 * span, fy_hi + 0.3 * span, fy_hi]),
    np.array([floor_z, floor_z, ceil_z + 0.6]),
)
axis_labels = pd.DataFrame({SX: axis_label_px, SY: axis_label_py, LABEL: [Y, X, Z]})

segment = aes(x=SX, y=SY, xend=SX_END, yend=SY_END)
plot = (
    ggplot()
    + geom_segment(
        aes(x=SX, y=SY, xend=SX_END, yend=SY_END, alpha=DEPTH), mesh_edges, color=BRAND, size=0.3, show_legend=False
    )
    + scale_alpha_continuous(range=(0.35, 0.9))
    + geom_segment(segment, axis_lines, color=INK_SOFT, size=0.6)
    + geom_segment(segment, z_tick_leaders, color=INK_SOFT, size=0.6)
    + geom_text(aes(SX, SY, label=LABEL), ticks, color=INK_SOFT, size=8)
    + geom_text(aes(SX, SY, label=LABEL), z_ticks, color=INK_SOFT, size=8, ha="left")
    + geom_text(aes(SX, SY, label=LABEL), axis_labels, color=INK, size=10, fontweight="bold")
    + labs(title="wireframe-3d-basic · python · plotnine · anyplot.ai")
    + coord_fixed(ratio=1)
    + theme_void(base_size=7)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=12, ha="center"),
        figure_size=(8, 4.5),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
