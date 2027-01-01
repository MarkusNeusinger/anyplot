"""anyplot.ai
surface-basic: Basic 3D Surface Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-11
"""

import math
import os
import pathlib
import sys
from itertools import pairwise


# pygal.py would shadow the pygal package when run from its own directory
script_dir = str(pathlib.Path(__file__).parent)
sys.path = [p for p in sys.path if p != script_dir and p != "."]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint "fields" ramp: coloured cells that fill the plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def nice_step(lo, hi, n=5):
    """A round tick step (1, 2, 2.5, 5 times a power of ten) giving about n ticks over lo..hi."""
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    return next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)


# Constants
AZIMUTH = np.radians(35)  # view rotation about the vertical axis
ELEVATION = np.radians(32)  # oblique angle: peaks and valleys both visible
Z_SCALE = 3.0  # drawn height of one z unit, in x/y grid units
CANVAS_W, CANVAS_H = 3200, 1800
PLOT_W, PLOT_H = 3140, 1674  # pygal's drawing area in px; ranges below are set in these px
FONT = 44  # tick and axis-label text size in px
TICK_LEN, TICK_GAP = 26, 18  # tick mark length and gap to its number, px
MAX_GRID = 50  # most grid points per axis that are drawn; a finer table is thinned
CELL_ROWS = 4  # stroke rows that fill one grid cell
BAR_W = 64  # colour bar width, px

# Columns: set these to your table's column names
X_COL = "x"  # role: x
Y_COL = "y"  # role: y
Z_COL = "z"  # role: z

# Data: replace this block with your own long table, for example df = pd.read_csv("surface.csv")
grid = np.linspace(-5, 5, 31)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame(
    {X_COL: gx.ravel(), Y_COL: gy.ravel(), Z_COL: np.sin(np.sqrt(gx**2 + gy**2)).ravel() * np.cos(gx.ravel() * 0.5)}
)

# Plot: reads only df and the constants above
Zt = df.pivot_table(index=Y_COL, columns=X_COL, values=Z_COL, sort=True)
x, y = Zt.columns.to_numpy(float), Zt.index.to_numpy(float)
Z = Zt.to_numpy(float)
sx, sy = math.ceil(len(x) / MAX_GRID), math.ceil(len(y) / MAX_GRID)
x, y, Z = x[::sx], y[::sy], Z[::sy, ::sx]
X, Y = np.meshgrid(x, y)
x_lo, x_hi, y_lo, y_hi = x.min(), x.max(), y.min(), y.max()

# Round z axis bounds and ticks, shared by the z axis, the cell colours and the colour bar
z_step = nice_step(np.nanmin(Z), np.nanmax(Z))
z_lo = math.floor(np.nanmin(Z) / z_step + 1e-9) * z_step
z_hi = math.ceil(np.nanmax(Z) / z_step - 1e-9) * z_step
z_ticks = np.round(np.arange(z_lo, z_hi + z_step / 2, z_step), 10)
x_step, y_step = nice_step(x_lo, x_hi), nice_step(y_lo, y_hi)
x_ticks = np.round(np.arange(math.ceil(x_lo / x_step - 1e-9), math.floor(x_hi / x_step + 1e-9) + 1) * x_step, 10)
y_ticks = np.round(np.arange(math.ceil(y_lo / y_step - 1e-9), math.floor(y_hi / y_step + 1e-9) + 1) * y_step, 10)

# Oblique projection of data coordinates to screen units, then to px filling the plot area
corners = [(x_lo, y_lo), (x_hi, y_lo), (x_hi, y_hi), (x_lo, y_hi)]  # corner 0 is nearest the viewer
cx, cy = np.array([c[0] for c in corners]), np.array([c[1] for c in corners])
u_all = np.concatenate(
    [(X * np.cos(AZIMUTH) - Y * np.sin(AZIMUTH)).ravel(), cx * np.cos(AZIMUTH) - cy * np.sin(AZIMUTH)]
)


def v_of(px, py, pz):
    """Vertical screen coordinate: depth tilted by the elevation plus the scaled height."""
    return (px * np.sin(AZIMUTH) + py * np.cos(AZIMUTH)) * np.sin(ELEVATION) + pz * Z_SCALE * np.cos(ELEVATION)


v_all = np.concatenate([v_of(X, Y, Z).ravel(), v_of(cx, cy, z_lo), v_of(cx, cy, z_hi)])
u_min, u_max, v_min, v_max = u_all.min(), u_all.max(), v_all.min(), v_all.max()
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 220, 420, 60, 230  # room for tick numbers, axis names, colour bar
K = min((PLOT_W - MARGIN_L - MARGIN_R) / (u_max - u_min), (PLOT_H - MARGIN_T - MARGIN_B) / (v_max - v_min))
X0 = MARGIN_L + ((PLOT_W - MARGIN_L - MARGIN_R) - K * (u_max - u_min)) / 2
Y0 = MARGIN_B + ((PLOT_H - MARGIN_T - MARGIN_B) - K * (v_max - v_min)) / 2


def screen(px, py, pz):
    """Data coordinates to px in the plot area (origin bottom left)."""
    u = px * np.cos(AZIMUTH) - py * np.sin(AZIMUTH)
    return X0 + K * (u - u_min), Y0 + K * (v_of(px, py, pz) - v_min)


SX, SY = screen(X, Y, Z)
DEPTH = X * np.sin(AZIMUTH) + Y * np.cos(AZIMUTH)  # larger = farther from the viewer

# Series are collected as (name, points, colour, stroke width, extra add() options), in drawing order
series = []
base = [screen(cx_, cy_, z_lo) for cx_, cy_ in corners]
for c in (1, 2):  # the two back base edges lie behind the surface
    series.append((f"back edge {c}", [base[c], base[c + 1]], INK_MUTED, 4, {}))

# Surface: each grid cell is a quad filled by a serpentine stroke, far cells first so near slopes hide far ones
cells = []
for i in range(Z.shape[0] - 1):
    for j in range(Z.shape[1] - 1):
        zc = Z[i : i + 2, j : j + 2]
        if np.isfinite(zc).all():
            cells.append((DEPTH[i : i + 2, j : j + 2].mean(), i, j))
cells.sort(reverse=True)
hover = []
for n, (_, i, j) in enumerate(cells):
    p00, p01, p10, p11 = (np.array([SX[a, b], SY[a, b]]) for a, b in ((i, j), (i, j + 1), (i + 1, j), (i + 1, j + 1)))
    rows = [(p00 + (p10 - p00) * s, p01 + (p11 - p01) * s) for s in (np.arange(CELL_ROWS) + 0.5) / CELL_ROWS]
    path = []
    for r, (left, right) in enumerate(rows):
        path += [left, right] if r % 2 == 0 else [right, left]
    quad = np.array([p00, p01, p11, p10])
    area = abs(np.dot(quad[:, 0], np.roll(quad[:, 1], -1)) - np.dot(quad[:, 1], np.roll(quad[:, 0], -1))) / 2
    row_len = np.mean([np.linalg.norm(right - left) for left, right in rows])
    width = max(1.3 * area / (CELL_ROWS * row_len), 3)
    z_mean = Z[i : i + 2, j : j + 2].mean()
    colour = ramp_color(SEQ_FIELDS, (z_mean - z_lo) / (z_hi - z_lo))
    series.append((f"cell {n}", [tuple(p) for p in path], colour, width, {}))
    centre = quad.mean(axis=0)
    text = f"{X_COL} {X[i : i + 2, j : j + 2].mean():.2f}, {Y_COL} {Y[i : i + 2, j : j + 2].mean():.2f}, {Z_COL} {z_mean:.2f}"
    hover.append({"value": tuple(centre), "node": {"r": 14, "opacity": 0}, "formatter": lambda _, s=text: s})

# Axes: front base edges, the z axis at the left corner, and tick marks with their numbers
left_c = min(range(4), key=lambda c: base[c][0])
for c in (0, 3):
    series.append((f"front edge {c}", [base[c], base[(c + 1) % 4]], INK_MUTED, 4, {}))
zx, zy = corners[left_c]
z_axis_x = base[left_c][0]
series.append(("z axis", [base[left_c], screen(zx, zy, z_hi)], INK_MUTED, 4, {}))

labels = []
centre_px = np.mean(base, axis=0)


def num(v):
    return f"{v + 0:g}"


def add_labels(ticks, name, along_x):
    """Ticks on a front base edge: a short mark along the outward normal, the number beyond it."""
    a, b = (np.array(base[0]), np.array(base[1])) if along_x else (np.array(base[0]), np.array(base[3]))
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([d[1], -d[0]])
    n = n if np.dot(n, (a + b) / 2 - centre_px) > 0 else -n
    for t in ticks:
        p = np.array(screen(t, y_lo, z_lo) if along_x else screen(x_lo, t, z_lo))
        txt = num(t)
        reach = TICK_LEN + TICK_GAP + 0.5 * (abs(n[0]) * 0.6 * FONT * len(txt) + abs(n[1]) * FONT * 0.75)
        series.append((f"{name} tick {t}", [tuple(p), tuple(p + n * TICK_LEN)], INK_MUTED, 4, {}))
        labels.append({"value": tuple(p + n * reach), "label": txt})
    labels.append({"value": tuple((a + b) / 2 + n * 190), "label": name})


add_labels(x_ticks, X_COL, True)
add_labels(y_ticks, Y_COL, False)
for zt in z_ticks:
    py_ = screen(zx, zy, zt)[1]
    txt = num(zt)
    series.append((f"z tick {zt}", [(z_axis_x, py_), (z_axis_x - TICK_LEN, py_)], INK_MUTED, 4, {}))
    labels.append({"value": (z_axis_x - TICK_LEN - TICK_GAP - 0.3 * FONT * len(txt), py_), "label": txt})
labels.append({"value": (z_axis_x, screen(zx, zy, z_hi)[1] + 70), "label": Z_COL})

# Colour bar right of the surface, in the cell colours: one stroked block per step, with round ticks
bar_x = X0 + K * (u_max - u_min) + 230
bar_y0, bar_y1 = screen(zx, zy, z_lo)[1], screen(zx, zy, z_hi)[1]
N_STEPS = 64
edges = np.linspace(bar_y0, bar_y1, N_STEPS + 1)
for s in range(N_STEPS):
    colour = ramp_color(SEQ_FIELDS, (s + 0.5) / N_STEPS)
    series.append(
        (
            f"bar {s}",
            [(bar_x, edges[s]), (bar_x, edges[s + 1] + 1.5)],
            colour,
            BAR_W,
            {"stroke_style": {"linecap": "butt"}},
        )
    )
for zt in z_ticks:
    py_ = bar_y0 + (zt - z_lo) / (z_hi - z_lo) * (bar_y1 - bar_y0)
    txt = num(zt)
    series.append((f"bar tick {zt}", [(bar_x + BAR_W / 2, py_), (bar_x + BAR_W / 2 + TICK_LEN, py_)], INK, 4, {}))
    labels.append({"value": (bar_x + BAR_W / 2 + TICK_LEN + TICK_GAP + 0.3 * FONT * len(txt), py_), "label": txt})
labels.append({"value": (bar_x, bar_y1 + 70), "label": Z_COL})
# pygal draws printed labels about 43 px right of and 60 px below the point they are given
labels = [{**lab, "value": (lab["value"][0] - 43, lab["value"][1] + 60)} for lab in labels]

# Style: series colours follow the add() order below
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(s[2] for s in series) + (INK, INK),
    title_font_size=56,
    label_font_size=FONT,
    major_label_font_size=FONT,
    legend_font_size=FONT,
    value_font_size=FONT,
    stroke_width=4,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
)

# pygal fixes printed labels at 10px in its stylesheet; raise them to the tick size
label_css = f"inline:.text-overlay text.label {{font-size: {FONT}px !important; fill: {INK} !important; text-anchor: middle; dominant-baseline: central;}}"
# the Style's stroke width sits on .line itself, so each series' own width has to be inherited from its group
width_css = "inline:.series .line {stroke-width: inherit !important;}"
chart = pygal.XY(
    css=["file://style.css", "file://graph.css", label_css, width_css],
    style=style,
    width=CANVAS_W,
    height=CANVAS_H,
    title="surface-basic · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(0, PLOT_W),
    range=(0, PLOT_H),
    margin=30,
    show_dots=False,
    stroke=True,
    print_labels=True,
    print_values=False,
)

for name, pts, _, width, extra in series:
    chart.add(
        name,
        pts,
        show_dots=False,
        stroke_style={"width": width, "linejoin": "round", "linecap": "round", **extra.get("stroke_style", {})},
    )
chart.add("axis numbers", labels, stroke=False, show_dots=True, dots_size=0.1)
chart.add("values", hover, stroke=False, show_dots=True)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
