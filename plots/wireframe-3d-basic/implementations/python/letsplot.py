"""anyplot.ai
wireframe-3d-basic: Basic 3D Wireframe Plot
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-04
"""

import math
import os
import shutil
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: first series color is always position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (lines on the page), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


# Constants
def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def isometric_project(x_3d, y_3d, z_3d):
    """Oblique isometric view: 2D screen position of a 3D point."""
    return x_3d - y_3d, (x_3d + y_3d) * 0.5 + z_3d


# Columns: set these to your table's column names
X = "X"  # role: x
Y = "Y"  # role: y
Z = "Z"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("surface.csv")
# One row per grid point of the ripple surface z = sin(sqrt(x^2 + y^2)), 28 x 28 points
grid_x, grid_y = np.meshgrid(np.linspace(-6, 6, 28), np.linspace(-6, 6, 28))
df = pd.DataFrame({X: grid_x.ravel(), Y: grid_y.ravel(), Z: np.sin(np.sqrt(grid_x**2 + grid_y**2)).ravel()})

# Plot
surface = df.pivot_table(index=Y, columns=X, values=Z)
xs = surface.columns.to_numpy(dtype=float)
ys = surface.index.to_numpy(dtype=float)
zs = surface.to_numpy(dtype=float)
x_min, x_max = xs.min(), xs.max()
y_min, y_max = ys.min(), ys.max()
z_min, z_max = np.nanmin(zs), np.nanmax(zs)
x_span, y_span, z_span = x_max - x_min, y_max - y_min, z_max - z_min

# Axis frame sits below the surface and is pulled out from its front corner, so it does not collide with the mesh
floor = z_min - 0.3 * z_span
tick = 0.15 * z_span
axis_x = x_min - 0.17 * x_span
axis_y = y_min - 0.17 * y_span

# Wireframe: one path per grid line in each direction, every vertex at its z value
mesh = []
for j, xv in enumerate(xs):
    px, py = isometric_project(xv, ys, zs[:, j])
    mesh += [{"x": px[i], "y": py[i], "z": zs[i, j], "line": f"x_{j}", "order": i} for i in range(len(ys))]
for i, yv in enumerate(ys):
    px, py = isometric_project(xs, yv, zs[i, :])
    mesh += [{"x": px[j], "y": py[j], "z": zs[i, j], "line": f"y_{i}", "order": j} for j in range(len(xs))]
mesh_df = pd.DataFrame(mesh)

# Axis frame: ground-plane edges, a vertical Z axis and ticks, drawn in the same projected space
x_ticks = np.linspace(x_min, x_max, 5)
y_ticks = np.linspace(y_min, y_max, 5)
z_ticks = np.linspace(z_min, z_max, 5)
frame = [
    ((axis_x, axis_y, floor), (x_max, axis_y, floor)),
    ((axis_x, axis_y, floor), (axis_x, y_max, floor)),
    ((axis_x, axis_y, floor), (axis_x, axis_y, z_max + 0.25 * z_span)),
]
frame += [((v, axis_y, floor), (v, axis_y, floor - tick)) for v in x_ticks]
frame += [((axis_x, v, floor), (axis_x, v, floor - tick)) for v in y_ticks]
frame += [((axis_x, axis_y, v), (axis_x - tick, axis_y, v)) for v in z_ticks]
axis_df = pd.DataFrame(
    [
        {"x": a[0], "y": a[1], "xend": b[0], "yend": b[1]}
        for a, b in ((isometric_project(*p0), isometric_project(*p1)) for p0, p1 in frame)
    ]
)

labels = [(v, axis_y, floor - 2 * tick, f"{v:.3g}") for v in x_ticks]
labels += [(axis_x, v, floor - 2 * tick, f"{v:.3g}") for v in y_ticks]
labels += [(axis_x - 3.2 * tick, axis_y, v, f"{v:.1f}") for v in z_ticks]
tick_label_df = pd.DataFrame(
    [{"x": px, "y": py, "label": text} for (px, py), text in ((isometric_project(*p[:3]), p[3]) for p in labels)]
)

titles = [
    (x_max + 0.07 * x_span, axis_y, floor - 1.6 * tick, X),
    (axis_x, y_max + 0.07 * y_span, floor - 1.6 * tick, Y),
    (axis_x - 1.6 * tick, axis_y, z_max + 0.35 * z_span, Z),
]
axis_title_df = pd.DataFrame(
    [{"x": px, "y": py, "label": text} for (px, py), text in ((isometric_project(*p[:3]), p[3]) for p in titles)]
)

plot = (
    ggplot()
    + geom_path(aes(x="x", y="y", group="line", color="z"), data=mesh_df, size=0.6, alpha=0.9)
    + scale_color_gradientn(colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], name=Z)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=axis_df, color=INK_SOFT, size=0.6)
    + geom_text(aes(x="x", y="y", label="label"), data=tick_label_df, color=INK_SOFT, size=4)
    + geom_text(aes(x="x", y="y", label="label"), data=axis_title_df, color=INK, size=4.2, fontface="bold")
    + ggsize(800, 450)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, color=INK, hjust=0.5),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
    + labs(title="wireframe-3d-basic · python · letsplot · anyplot.ai")
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

# Move files from lets-plot-images to current directory
for ext in ["png", "html"]:
    src = f"lets-plot-images/plot-{THEME}.{ext}"
    dst = f"plot-{THEME}.{ext}"
    if os.path.exists(src):
        shutil.move(src, dst)
