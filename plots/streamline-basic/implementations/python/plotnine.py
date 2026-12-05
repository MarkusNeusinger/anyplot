"""anyplot.ai
streamline-basic: Basic Streamline Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for colored marks (lines), low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
N_RINGS = 8  # streamlines, one seed per ring, spread from centre to domain edge
ARROWS_PER_LINE = 2  # direction arrowheads along each streamline

# Columns: set these to your table's column names
X = "X position (m)"  # role: x
Y = "Y position (m)"  # role: y
U = "Horizontal velocity (m/s)"  # role: u
V = "Vertical velocity (m/s)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
grid = np.linspace(-3, 3, 40)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), U: -gy.ravel(), V: gx.ravel()})

# Plot: reads only df and the constants above
pts = df.dropna(subset=[X, Y, U, V])
u_interp = LinearNDInterpolator(pts[[X, Y]].to_numpy(), pts[U].to_numpy(), fill_value=0.0)
v_interp = LinearNDInterpolator(pts[[X, Y]].to_numpy(), pts[V].to_numpy(), fill_value=0.0)


def velocity(_, pos):
    return [u_interp(pos[0], pos[1]).item(), v_interp(pos[0], pos[1]).item()]


def left_domain(_, pos):
    """Positive inside the data's extent, negative once the line leaves it."""
    return min(pos[0] - pts[X].min(), pts[X].max() - pos[0], pos[1] - pts[Y].min(), pts[Y].max() - pos[1])


left_domain.terminal = True

# One seed per ring on the horizontal midline, from near the centre out to 95% of the domain
cx, cy = pts[X].mean(), pts[Y].mean()
seed_x = cx + np.linspace(0.12, 0.95, N_RINGS) * (pts[X].max() - cx)
lines, heads = [], []
for i, x0 in enumerate(seed_x):
    speed0 = np.hypot(velocity(0, [x0, cy])[0], velocity(0, [x0, cy])[1])
    if not speed0 > 0:
        continue  # seed outside the data's extent or at a stagnation point
    duration = 2 * np.pi * (x0 - cx) / speed0  # one full revolution closes the loop
    sol = solve_ivp(
        velocity,
        [0, duration],
        [x0, cy],
        t_eval=np.linspace(0, duration, 400),
        events=left_domain,
        atol=1e-6 * (pts[X].max() - pts[X].min()),
    )
    px, py = sol.y
    speed = np.hypot(u_interp(px, py), v_interp(px, py))
    lines.append(pd.DataFrame({X: px, Y: py, "speed": speed, "line": i}))
    for k in range(ARROWS_PER_LINE):
        j = int(((k + 0.35 * (i % 3)) / ARROWS_PER_LINE + 0.1) % 1 * (len(px) - 2))
        heads.append({X: px[j], Y: py[j], "xend": px[j + 1], "yend": py[j + 1], "speed": speed[j]})

df_lines = pd.concat(lines, ignore_index=True)
df_heads = pd.DataFrame(heads)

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
    legend_position="bottom",
    legend_background=element_rect(fill=PAGE_BG, color="none"),
    legend_key=element_rect(fill=PAGE_BG, color="none"),
    legend_text=element_text(size=8, color=INK_SOFT),
    legend_title=element_text(size=10, color=INK),
)

plot = (
    ggplot(df_lines, aes(x=X, y=Y, color="speed"))
    + geom_path(aes(group="line"), size=1.0)
    + geom_segment(
        aes(x=X, y=Y, xend="xend", yend="yend", color="speed"),
        data=df_heads,
        size=1.0,
        arrow=arrow(type="closed", length=0.09, angle=22),
        show_legend=False,
    )
    + scale_color_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS], name="Flow speed (m/s)")
    + coord_fixed(ratio=1)
    + labs(title="streamline-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
