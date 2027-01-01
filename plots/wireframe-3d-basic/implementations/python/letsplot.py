""" anyplot.ai
wireframe-3d-basic: Basic 3D Wireframe Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 82/100 | Updated: 2027-01-01
"""

import os
import shutil
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_rect,
    element_text,
    geom_path,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_gradientn,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp (marks stops: colored lines on the page), sampled at 256 even steps
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


IMPRINT_SEQ = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
X_AXIS = "X"  # role: x
Y_AXIS = "Y"  # role: y
Z_AXIS = "Z"  # role: z

# Isometric projection from 3D to 2D
TICK = 0.3


def isometric_project(x_3d, y_3d, z_3d):
    x_iso = x_3d - y_3d
    y_iso = (x_3d + y_3d) * 0.5 + z_3d
    return x_iso, y_iso


# Data: replace this block with your own grid, one row per grid point
x = np.linspace(-6, 6, 28)
y = np.linspace(-6, 6, 28)
grid_x, grid_y = np.meshgrid(x, y)
df = pd.DataFrame({X_AXIS: grid_x.ravel(), Y_AXIS: grid_y.ravel(), Z_AXIS: np.sin(np.hypot(grid_x, grid_y)).ravel()})

# Plot
table = df.pivot(index=Y_AXIS, columns=X_AXIS, values=Z_AXIS)
X, Y = np.meshgrid(table.columns.to_numpy(), table.index.to_numpy())
Z = table.to_numpy()

X_MIN, X_MAX = float(df[X_AXIS].min()), float(df[X_AXIS].max())
Y_MIN, Y_MAX = float(df[Y_AXIS].min()), float(df[Y_AXIS].max())
Z_MIN, Z_MAX = float(df[Z_AXIS].min()), float(df[Z_AXIS].max())
FLOOR = Z_MIN - 1.0  # reference plane below the surface, for the axis frame
# Pull the axis-frame corner outward from the data extent so the frame reads
# as a detached reference box instead of colliding with the mesh's own front vertex
AXIS_X = X_MIN - 2.0
AXIS_Y = Y_MIN - 2.0

# Wireframe mesh, colored by height so elevation reads as a second visual cue
mesh = []

# X-direction lines (constant y index)
for j in range(X.shape[1]):
    x_2d, y_2d = isometric_project(X[:, j], Y[:, j], Z[:, j])
    for i in range(len(x_2d)):
        mesh.append({"x": x_2d[i], "y": y_2d[i], Z_AXIS: Z[i, j], "line": f"x_{j}", "order": i})

# Y-direction lines (constant x index)
for i in range(X.shape[0]):
    x_2d, y_2d = isometric_project(X[i, :], Y[i, :], Z[i, :])
    for j in range(len(x_2d)):
        mesh.append({"x": x_2d[j], "y": y_2d[j], Z_AXIS: Z[i, j], "line": f"y_{i}", "order": j})

mesh_df = pd.DataFrame(mesh)

# Axis frame: X/Y ground-plane edges plus a Z ladder, all drawn in the same
# isometric-projected space as the mesh (lets-plot has no native 3D axes)
axis_segs = []


def seg3(p0, p1):
    a = isometric_project(*p0)
    b = isometric_project(*p1)
    axis_segs.append({"x": a[0], "y": a[1], "xend": b[0], "yend": b[1]})


seg3((AXIS_X, AXIS_Y, FLOOR), (X_MAX, AXIS_Y, FLOOR))  # X-axis line
seg3((AXIS_X, AXIS_Y, FLOOR), (AXIS_X, Y_MAX, FLOOR))  # Y-axis line
seg3((AXIS_X, AXIS_Y, FLOOR), (AXIS_X, AXIS_Y, Z_MAX + 0.5))  # Z-axis line

X_TICKS = np.linspace(X_MIN, X_MAX, 5)
Y_TICKS = np.linspace(Y_MIN, Y_MAX, 5)
Z_TICKS = np.linspace(Z_MIN, Z_MAX, 5)

for xv in X_TICKS:
    seg3((xv, AXIS_Y, FLOOR), (xv, AXIS_Y, FLOOR - TICK))
for yv in Y_TICKS:
    seg3((AXIS_X, yv, FLOOR), (AXIS_X, yv, FLOOR - TICK))
for zv in Z_TICKS:
    seg3((AXIS_X, AXIS_Y, zv), (AXIS_X - TICK, AXIS_Y, zv))

axis_df = pd.DataFrame(axis_segs)

# Tick labels
tick_labels = []
for xv in X_TICKS:
    lx, ly = isometric_project(xv, AXIS_Y, FLOOR - TICK * 2)
    tick_labels.append({"x": lx, "y": ly, "label": f"{xv:.0f}"})
for yv in Y_TICKS:
    lx, ly = isometric_project(AXIS_X, yv, FLOOR - TICK * 2)
    tick_labels.append({"x": lx, "y": ly, "label": f"{yv:.0f}"})
for zv in Z_TICKS:
    lx, ly = isometric_project(AXIS_X - TICK * 2, AXIS_Y, zv + TICK)  # +TICK cancels the projected drop of the x offset
    tick_labels.append({"x": lx, "y": ly, "label": f"{zv:.1f}"})
tick_label_df = pd.DataFrame(tick_labels)

# Axis titles (X / Y / Z), placed just past the last tick on each axis
ax_x, ax_y = isometric_project(X_MAX + 0.8, AXIS_Y, FLOOR - TICK * 1.6)
ay_x, ay_y = isometric_project(AXIS_X, Y_MAX + 0.8, FLOOR - TICK * 1.6)
az_x, az_y = isometric_project(AXIS_X - TICK * 1.6, AXIS_Y, Z_MAX + 0.7)
axis_title_df = pd.DataFrame(
    [
        {"x": ax_x, "y": ax_y, "label": X_AXIS},
        {"x": ay_x, "y": ay_y, "label": Y_AXIS},
        {"x": az_x, "y": az_y, "label": Z_AXIS},
    ]
)

# Create plot with wireframe lines, colored by height, plus a minimal axis frame
plot = (
    ggplot()
    + geom_path(
        aes(x="x", y="y", group="line", color=Z_AXIS),
        data=mesh_df,
        size=0.6,
        tooltips=layer_tooltips().format("^color", ".2f").line(f"{Z_AXIS}|^color"),
    )
    + scale_color_gradientn(colors=IMPRINT_SEQ, name=Z_AXIS)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=axis_df, color=INK_SOFT, size=0.6, alpha=0.85)
    + geom_text(aes(x="x", y="y", label="label"), data=tick_label_df, color=INK_SOFT, size=3.5)
    + geom_text(aes(x="x", y="y", label="label"), data=axis_title_df, color=INK, size=4.2, fontface="bold")
    + ggsize(800, 450)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, color=INK, hjust=0.5),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
    )
    + labs(title="wireframe-3d-basic · python · letsplot · anyplot.ai")
)

# Setup and save
LetsPlot.setup_html()

ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

# Move files from lets-plot-images to current directory
for ext in ["png", "html"]:
    src = f"lets-plot-images/plot-{THEME}.{ext}"
    dst = f"plot-{THEME}.{ext}"
    if os.path.exists(src):
        shutil.move(src, dst)
