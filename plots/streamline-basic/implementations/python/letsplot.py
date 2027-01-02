"""anyplot.ai
streamline-basic: Basic Streamline Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    coord_cartesian,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_segment,
    ggplot,
    ggsize,
    labs,
    scale_color_gradientn,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave
from scipy.integrate import solve_ivp
from scipy.interpolate import LinearNDInterpolator


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette; the continuous speed scale is the imprint_seq ramp for marks (lines), stops per theme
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


# Constants
N_STREAMLINES = 8  # seed count: enough to show the pattern, few enough to stay separate
SEED_SPAN = (0.1, 0.93)  # seeds run from the domain center toward its right edge, as fractions of the half-width
CORNER_SPAN = (
    1.07,
    1.2,
    1.333,
)  # radii of the corner lines, as fractions of the half-width (beyond the inscribed circle)
CORNER_ANGLES = np.radians([45, 135, 225, 315])  # the four diagonals, where the corner lines are seeded
ARROWS_LOOP = 3  # arrowheads on each closed loop
ARROW_STEP = 4  # samples between the tail and the tip of one arrowhead segment
ARROW_HEAD = arrow(angle=24, length=9, type="closed")
PANEL_ASPECT = (
    0.86  # width / height of the panel on the 2400 x 2400 canvas beside the color bar, so x and y share one unit length
)
SPEED = "Speed (m/s)"  # name of the derived speed along each streamline, shown on the color bar

# Columns: set these to your table's column names
X = "x (m)"  # role: x
Y = "y (m)"  # role: y
U = "u (m/s)"  # role: u
V = "v (m/s)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
# A 30 x 30 grid of a rotating fluid vortex in a 6 m tank, u = -y, v = x (rigid rotation at 1 rad/s), one row per grid point
grid = np.linspace(-3, 3, 30)
grid_x, grid_y = np.meshgrid(grid, grid)
df = pd.DataFrame({X: grid_x.ravel(), Y: grid_y.ravel(), U: -grid_y.ravel(), V: grid_x.ravel()})

# Plot: reads only df and the constants above
field = df[[X, Y, U, V]].astype(float).dropna()
points = field[[X, Y]].to_numpy()
velocity = LinearNDInterpolator(points, field[[U, V]].to_numpy())

x_min, x_max = field[X].min(), field[X].max()
y_min, y_max = field[Y].min(), field[Y].max()
center_x, center_y = (x_min + x_max) / 2, (y_min + y_max) / 2
span = max(x_max - x_min, y_max - y_min)
half_width = 1.05 * max((x_max - x_min) / 2, (y_max - y_min) / 2 * PANEL_ASPECT)
speeds = np.hypot(field[U], field[V])
typical_speed = speeds[speeds > 0].median() if (speeds > 0).any() else 1.0
t_max = 4 * span / typical_speed


def field_velocity(t, point):
    uv = velocity([point])[0]
    return [0.0, 0.0] if np.isnan(uv).any() else list(uv)


def leaves_domain(t, point):
    return min(point[0] - x_min, x_max - point[0], point[1] - y_min, y_max - point[1])


leaves_domain.terminal = True
leaves_domain.direction = 0

# Seeds: closed loops along the horizontal midline, then one arc per diagonal corner and radius
half_extent = (x_max - x_min) / 2
seeds = [
    (np.array([center_x + offset, center_y]), True, ARROWS_LOOP)
    for offset in np.linspace(*SEED_SPAN, N_STREAMLINES) * half_extent
]
for radius in np.array(CORNER_SPAN) * half_extent:
    for corner, angle in enumerate(CORNER_ANGLES):
        corner_seed = np.array([center_x + radius * np.cos(angle), center_y + radius * np.sin(angle)])
        seeds.append((corner_seed, False, 1 - corner % 2))  # one arrowhead on two opposite corners per radius

rows = []
heads = []
for line_id, (seed, is_loop, n_arrows) in enumerate(seeds):

    def closes_loop(t, point, seed=seed):
        return np.hypot(point[0] - seed[0], point[1] - seed[1]) - 0.01 * span

    closes_loop.terminal = True
    closes_loop.direction = -1

    pieces = []
    for sign in (1,) if is_loop else (-1, 1):  # a corner arc runs both ways from its seed to the domain edge
        sol = solve_ivp(
            field_velocity,
            [0, sign * t_max],
            seed,
            method="RK45",
            dense_output=True,
            max_step=t_max / 1500,  # fine enough that no step jumps over the closing tolerance circle
            events=[leaves_domain, closes_loop] if is_loop else [leaves_domain],
        )
        if not sol.success or sol.t[-1] == 0:
            continue
        piece = sol.sol(np.linspace(0, sol.t[-1], 200))
        if is_loop and len(sol.t_events[1]):
            piece = np.column_stack([piece, seed])
        pieces.append(piece[:, ::-1] if sign < 0 else piece)  # backward piece reversed: the path follows the flow
    if not pieces:
        continue
    path = np.hstack(pieces)
    xs = np.clip(path[0], x_min, x_max)
    ys = np.clip(path[1], y_min, y_max)
    uv = velocity(xs, ys)
    line_speed = np.hypot(uv[:, 0], uv[:, 1])
    rows.append(pd.DataFrame({X: xs, Y: ys, SPEED: line_speed, "streamline": line_id}))

    # Arrowheads: short segments along the flow, spread evenly over the line
    last = len(xs) - 1 - ARROW_STEP
    for tail in (np.linspace(0, 1, n_arrows + 2)[1:-1] * last).astype(int):
        heads.append(
            {
                X: xs[tail],
                Y: ys[tail],
                "x_end": xs[tail + ARROW_STEP],
                "y_end": ys[tail + ARROW_STEP],
                SPEED: line_speed[tail],
            }
        )

lines = pd.concat(rows, ignore_index=True)
heads = pd.DataFrame(heads)
speed_low, speed_high = lines[SPEED].min(), lines[SPEED].max()

plot = (
    ggplot(lines, aes(x=X, y=Y, group="streamline", color=SPEED))
    + geom_path(size=1.2, alpha=0.9)
    + geom_segment(
        aes(x=X, y=Y, xend="x_end", yend="y_end", color=SPEED),
        data=heads,
        arrow=ARROW_HEAD,
        size=1.2,
        alpha=0.9,
        inherit_aes=False,
    )
    + scale_color_gradientn(
        colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], name=SPEED, limits=[speed_low, speed_high]
    )
    + labs(x=X, y=Y, title="streamline-basic · python · letsplot · anyplot.ai")
    + coord_cartesian(
        xlim=[center_x - half_width, center_x + half_width],
        ylim=[center_y - half_width / PANEL_ASPECT, center_y + half_width / PANEL_ASPECT],
    )
    + ggsize(600, 600)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_line(color=GRID, size=0.2),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        plot_title=element_text(size=16, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
    )
)

# Save: PNG scaled 4x to 2400 x 2400 px, plus the interactive HTML
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
