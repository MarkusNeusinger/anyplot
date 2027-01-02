"""anyplot.ai
streamline-basic: Basic Streamline Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import math
import os
import sys
from itertools import pairwise


# Remove this file's directory from sys.path so `import pygal` resolves to the
# installed package, not this script (which shares the same name).
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402
from scipy.integrate import solve_ivp  # noqa: E402
from scipy.interpolate import RegularGridInterpolator  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for marks (colored lines on the page), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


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


# Constants
SEED_RINGS = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)  # seed radii as a share of the domain half-width
LAP = 1.03  # trace this many laps of the seed circle, so each closed loop just closes
STEP = 0.005  # arc-length step between stored points, as a share of the domain half-width
EDGE = 0.875  # streamlines stop at this share of the domain half-width
ARROW_AT = (0.15, 0.65)  # positions of the arrowheads along each line, as a share of its length
ARROW_SIZE = 0.05  # arrowhead length as a share of the domain half-width

# Columns: set these to your table's column names
X = "X position (m)"  # role: x
Y = "Y position (m)"  # role: y
U = "Horizontal velocity (m/s)"  # role: u
V = "Vertical velocity (m/s)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
# Vortex flow with radial decay on a 41 x 41 grid: u = -y * k(r), v = x * k(r)
grid = np.linspace(-4, 4, 41)
gx, gy = np.meshgrid(grid, grid)
decay = 1.0 / (1.0 + 0.1 * np.hypot(gx, gy))
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), U: (-gy * decay).ravel(), V: (gx * decay).ravel()})

# Plot: reads only df and the constants above
xs = np.sort(df[X].dropna().unique())
ys = np.sort(df[Y].dropna().unique())
field = df.groupby([Y, X])[[U, V]].mean().reindex(pd.MultiIndex.from_product([ys, xs]))
u_interp = RegularGridInterpolator(
    (ys, xs), field[U].to_numpy().reshape(len(ys), len(xs)), bounds_error=False, fill_value=np.nan
)
v_interp = RegularGridInterpolator(
    (ys, xs), field[V].to_numpy().reshape(len(ys), len(xs)), bounds_error=False, fill_value=np.nan
)

cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
half_width = float(max(xs.max() - xs.min(), ys.max() - ys.min())) / 2
floor = 1e-3 * float(np.nanmax(np.hypot(field[U], field[V])))
limit = half_width * EDGE
arrow = ARROW_SIZE * half_width


def flow(p):
    """Field vector at p = (x, y); zero outside the grid or where the table has a gap."""
    return np.nan_to_num(np.array([u_interp((p[1], p[0])), v_interp((p[1], p[0]))], dtype=float))


def direction(s, p):
    w = flow(p)
    return w / max(np.hypot(*w), 1e-12)


def edge(s, p):
    return limit - max(abs(p[0] - cx), abs(p[1] - cy))


def stall(s, p):
    return np.hypot(*flow(p)) - floor


edge.terminal = stall.terminal = True

# Unit-speed streamlines: one per seed ring, integrated along the normalized field until the edge
lines = []
for ring in SEED_RINGS:
    radius = ring * half_width
    length = 2 * np.pi * radius * LAP
    speed0 = float(np.hypot(u_interp((cy, cx + radius)), v_interp((cy, cx + radius))))
    sol = solve_ivp(
        direction,
        (0.0, length),
        [cx + radius, cy],
        t_eval=np.arange(0.0, length, STEP * half_width),
        events=(edge, stall),
        rtol=1e-6,
        atol=1e-8,
    )
    if sol.y.shape[1] > 10 and np.isfinite(speed0):
        lines.append((speed0, sol.y.T))

speeds = [speed for speed, _ in lines]
span = max(speeds, default=0.0) - min(speeds, default=0.0)

# One series per streamline: the line, then small open arrowheads (breaks between the pieces)
hover = {"r": 9, "opacity": 0}
series = []
colors = []
for speed, pts in lines:
    shade = (speed - min(speeds)) / span if span > 0 else 0.0
    colors.append(ramp_color(SEQ_MARKS, shade))
    pieces = [pts]
    for share in ARROW_AT:
        i = int(share * (len(pts) - 2)) + 1
        tangent = pts[i + 1] - pts[i - 1]
        tangent = tangent / np.hypot(*tangent)
        normal = np.array([-tangent[1], tangent[0]])
        back = pts[i] - arrow * tangent
        pieces.append(np.array([back + 0.6 * arrow * normal, pts[i], back - 0.6 * arrow * normal]))
    values = []
    for piece in pieces:
        values += [{"value": (float(x), float(y)), "node": hover} for x, y in piece] + [None]
    series.append((f"{speed:.1f} m/s", values[:-1]))

# Style
title = "streamline-basic · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(colors),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=6,
    stroke_opacity="1",
)

chart = pygal.XY(
    style=custom_style,
    width=2400,
    height=2400,
    stroke=True,
    show_dots=True,
    dots_size=0,
    allow_interruptions=True,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    title=title,
    x_title=X,
    y_title=Y,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(float(xs.min()), float(xs.max())),
    range=(float(ys.min()), float(ys.max())),
    margin_left=189,
    margin_right=189,
    margin_top=10,
    margin_bottom=120,
    spacing=40,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
    ],
)
for name, values in series:
    chart.add(name, values, formatter=lambda p: f"({p[0]:.2f} m, {p[1]:.2f} m)")

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
