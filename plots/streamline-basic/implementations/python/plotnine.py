"""anyplot.ai
streamline-basic: Basic Streamline Plot
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-14
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    arrow,
    coord_fixed,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_segment,
    ggplot,
    labs,
    scale_color_gradientn,
    theme,
    theme_minimal,
)
from scipy.integrate import solve_ivp
from scipy.interpolate import LinearNDInterpolator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for colored marks (lines), low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
N_STREAMLINES = 6  # one seed per radius, started across the whole domain
N_ARROWS = 2  # direction arrows per streamline

# Columns: set these to your table's column names
X = "X position (m)"  # role: x
Y = "Y position (m)"  # role: y
U = "Horizontal velocity (m/s)"  # role: u
V = "Vertical velocity (m/s)"  # role: v

# Data: replace this block with your own grid, one row per grid point
# (for example df = pd.read_csv("field.csv")); here a vortex u = -y, v = x
grid_x = np.linspace(-3, 3, 40)
grid_y = np.linspace(-3, 3, 40)
gx, gy = np.meshgrid(grid_x, grid_y)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), U: -gy.ravel(), V: gx.ravel()})

# Plot: reads only df and the constants above
field = df.dropna(subset=[X, Y, U, V])
points = field[[X, Y]].to_numpy(dtype=float)
u_interp = LinearNDInterpolator(points, field[U].to_numpy(dtype=float), fill_value=0)
v_interp = LinearNDInterpolator(points, field[V].to_numpy(dtype=float), fill_value=0)


def velocity(_, pos):
    return [u_interp(pos[0], pos[1]), v_interp(pos[0], pos[1])]


# One seed per radius along the x axis, from near the center to near the edge
reach = min(np.abs(points).max(axis=0))
seeds = [(r, 0.0) for r in np.linspace(0.15, 0.92, N_STREAMLINES) * reach]
t_end = 2 * np.pi  # one revolution of the vortex (angular rate 1)

paths = []
arrows = []
for i, seed in enumerate(seeds):
    sol = solve_ivp(velocity, [0, t_end], seed, t_eval=np.linspace(0, t_end, 400), rtol=1e-6, atol=1e-8)
    px, py = sol.y
    speed = np.hypot(u_interp(px, py), v_interp(px, py))
    paths.append(pd.DataFrame({"x": px, "y": py, "line": i, "speed": speed}))
    for k in range(N_ARROWS):
        j = int(len(px) * (k + 0.5) / N_ARROWS)
        arrows.append({"x": px[j], "y": py[j], "xend": px[j + 1], "yend": py[j + 1], "speed": speed[j]})

df_paths = pd.concat(paths, ignore_index=True)
df_arrows = pd.DataFrame(arrows)
speed_label = "Flow speed (m/s)"

anyplot_theme = theme(
    figure_size=(6, 6),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
    panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    axis_title=element_text(size=10, color=INK),
    axis_text=element_text(size=8, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(size=12, color=INK),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(size=8, color=INK_SOFT),
    legend_title=element_text(size=9, color=INK),
)

plot = (
    ggplot(df_paths, aes(x="x", y="y", group="line", color="speed"))
    + geom_path(size=1.1)
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend", color="speed"),
        data=df_arrows,
        size=1.1,
        arrow=arrow(angle=28, length=0.14, type="closed"),
        inherit_aes=False,
    )
    + scale_color_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS], name=speed_label)
    + labs(x=X, y=Y, title="streamline-basic · python · plotnine · anyplot.ai")
    + coord_fixed(ratio=1)
    + theme_minimal()
    + anyplot_theme
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
