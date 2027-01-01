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

# Imprint sequential ramp for fields (coloured cells that fill the plot), per theme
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


def nice_ticks(lo, hi, n=5):
    """Round tick values (1, 2 or 5 times a power of ten) covering lo..hi in about n steps."""
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 5, 10) if m * mag >= raw)
    first = math.ceil(lo / step - 1e-9)
    last = math.floor(hi / step + 1e-9)
    return [k * step + 0 for k in range(first, last + 1)], step


def tick_text(v):
    """Tick text without float noise or a negative zero."""
    return f"{round(v, 6) + 0:g}"


# Constants
AZIMUTH = np.radians(38)  # view rotation about the vertical axis
ELEVATION = np.radians(30)  # oblique angle: peaks and valleys both visible
Z_SCALE = 2.6  # drawn height of one z unit, in x/y grid units
MAX_GRID_LINES = 40  # at most this many grid rows and columns are drawn
N_BAR = 96  # slices of the colour bar
CANVAS_W, CANVAS_H, CANVAS_MARGIN = 3200, 1800, 30
TITLE = "surface-basic · python · pygal · anyplot.ai"
TEXT_PX = 44  # tick text size
TICK_PX = 26  # length of a tick mark
GAP_PX = 16  # space between a tick mark and its number
LABEL_LIFT = 43  # pixels pygal drops a printed label below its point
LABEL_PUSH = 47  # pixels pygal moves a printed label to the right of its point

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
Zt = Zt.iloc[:: math.ceil(Zt.shape[0] / MAX_GRID_LINES), :: math.ceil(Zt.shape[1] / MAX_GRID_LINES)]
x, y = Zt.columns.to_numpy(float), Zt.index.to_numpy(float)
X, Y = np.meshgrid(x, y)
Z = Zt.to_numpy(float)
x_lo, x_hi, y_lo, y_hi = x.min(), x.max(), y.min(), y.max()
_, z_step = nice_ticks(float(np.nanmin(Z)), float(np.nanmax(Z)), 4)
z_lo = math.floor(float(np.nanmin(Z)) / z_step) * z_step  # z axis and colour bar run over round limits
z_hi = math.ceil(float(np.nanmax(Z)) / z_step) * z_step
z_ticks, _ = nice_ticks(z_lo, z_hi, round((z_hi - z_lo) / z_step))
x_ticks, _ = nice_ticks(x_lo, x_hi)
y_ticks, _ = nice_ticks(y_lo, y_hi)


def project(px, py, pz):
    """Oblique projection of data coordinates onto the screen plane (v grows upwards, depth away)."""
    xr = px * np.cos(AZIMUTH) - py * np.sin(AZIMUTH)
    depth = px * np.sin(AZIMUTH) + py * np.cos(AZIMUTH)
    return xr, depth * np.sin(ELEVATION) + pz * Z_SCALE * np.cos(ELEVATION)


def depth_of(px, py):
    return px * np.sin(AZIMUTH) + py * np.cos(AZIMUTH)


U, V = project(X, Y, Z)
corners = [(x_lo, y_lo), (x_hi, y_lo), (x_hi, y_hi), (x_lo, y_hi)]  # front, right, back, left
base = [project(cx, cy, z_lo) for cx, cy in corners]
zx, zy = corners[3]  # the z axis stands on the left corner

# Layout: pygal's drawing area in pixels, and one scale (pixels per unit) for both screen directions
probe = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    title=TITLE,
    show_legend=False,
    margin=CANVAS_MARGIN,
    style=Style(title_font_size=56),
)
probe.setup()
view_w, view_h = CANVAS_W - probe.margin_box.x, CANVAS_H - probe.margin_box.y
PAD_LEFT, PAD_RIGHT, PAD_BOTTOM, PAD_TOP = 170, 370, 110, 50
u_min = min(np.nanmin(U), min(b[0] for b in base))
u_max = max(np.nanmax(U), max(b[0] for b in base))
v_min = min(np.nanmin(V), min(b[1] for b in base))
v_max = max(np.nanmax(V), max(b[1] for b in base), project(zx, zy, z_hi)[1])
scale = min((view_w - PAD_LEFT - PAD_RIGHT) / (u_max - u_min), (view_h - PAD_BOTTOM - PAD_TOP) / (v_max - v_min))
px = 1 / scale  # one screen pixel in projected units
half_u = (view_w / scale - (u_max - u_min)) / 2  # spare width, shared left and right


def label_width(text):
    return 0.6 * TEXT_PX * len(text)


# Cells: one closed four-cornered shape per grid cell, far cells first, coloured by mean height
cells = []
for i in range(Z.shape[0] - 1):
    for j in range(Z.shape[1] - 1):
        idx = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
        zs = [Z[c] for c in idx]
        if not np.all(np.isfinite(zs)):
            continue
        zm = float(np.mean(zs))
        cx, cy = float(np.mean([X[c] for c in idx])), float(np.mean([Y[c] for c in idx]))
        ring = [(float(U[c]), float(V[c])) for c in idx]
        cells.append((depth_of(cx, cy), cx, cy, zm, ring + ring[:1]))
cells.sort(key=lambda c: -c[0])

# Axes: back base edges first, front base edges, the z axis and the tick marks after the surface
back_edges = [[base[1], base[2]], [base[2], base[3]]]
front_edges = [[base[0], base[1]], [base[0], base[3]], [project(zx, zy, z_lo), project(zx, zy, z_hi)]]
tick_segs, labels = [], []
for zt in z_ticks:
    tu, tv = project(zx, zy, zt)
    tick_segs.append([(tu - TICK_PX * px, tv), (tu, tv)])
    labels.append((tu - (TICK_PX + GAP_PX + label_width(tick_text(zt)) / 2) * px, tv, tick_text(zt)))
zu, zv = project(zx, zy, z_hi)
labels.append((zu, zv + 55 * px, Z_COL))


def edge_ticks(ticks, at, edge_dir):
    """Tick marks and numbers along a front edge, pointing away from the base."""
    for t in ticks:
        tu, tv = at(t)
        du, dv = edge_dir
        n = math.hypot(du, dv)
        du, dv = du / n, dv / n
        tick_segs.append([(tu, tv), (tu + du * TICK_PX * px, tv + dv * TICK_PX * px)])
        text = tick_text(t)
        off = TICK_PX + GAP_PX
        labels.append((tu + (du * off + math.copysign(label_width(text) / 2, du)) * px, tv + dv * off * px, text))


# outward directions on screen: away from the base across the x = x_lo edge and the y = y_lo edge
out_x = (project(0, -1, 0)[0] - project(0, 0, 0)[0], (project(0, -1, 0)[1] - project(0, 0, 0)[1]))
out_y = (project(-1, 0, 0)[0] - project(0, 0, 0)[0], (project(-1, 0, 0)[1] - project(0, 0, 0)[1]))
edge_ticks(x_ticks, lambda t: project(t, y_lo, z_lo), out_x)
edge_ticks(y_ticks, lambda t: project(x_lo, t, z_lo), out_y)
for title, (pa, pb), (du, dv) in ((X_COL, (corners[0], corners[1]), out_x), (Y_COL, (corners[0], corners[3]), out_y)):
    mu, mv = project((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, z_lo)
    n = math.hypot(du, dv)
    labels.append((mu + du / n * 150 * px, mv + dv / n * 150 * px - 20 * px, title))

# Colour bar: as tall as the z axis, square ends, the same ramp as the cells
bar_w = 60 * px
bar_left = u_max + 110 * px
bar_v0, bar_v1 = project(zx, zy, z_lo)[1], project(zx, zy, z_hi)[1]
bar_edges = np.linspace(bar_v0, bar_v1, N_BAR + 1)
bar_slices = []
for b in range(N_BAR):
    top = min(bar_edges[b + 1] + 0.6 * px, bar_v1)  # overlap a hair so no seam shows
    bar_slices.append(
        (
            ramp_color(SEQ_FIELDS, (b + 0.5) / N_BAR),
            [
                (bar_left, bar_edges[b]),
                (bar_left + bar_w, bar_edges[b]),
                (bar_left + bar_w, top),
                (bar_left, top),
                (bar_left, bar_edges[b]),
            ],
        )
    )
for zt in z_ticks:
    bv = bar_v0 + (zt - z_lo) / (z_hi - z_lo) * (bar_v1 - bar_v0)
    tick_segs.append([(bar_left + bar_w, bv), (bar_left + bar_w + TICK_PX * px, bv)])
    labels.append((bar_left + bar_w + (TICK_PX + GAP_PX + label_width(tick_text(zt)) / 2) * px, bv, tick_text(zt)))
labels.append((bar_left + bar_w / 2, bar_v1 + 55 * px, Z_COL))

# Style: series colours follow the add() order below
cell_colors = [ramp_color(SEQ_FIELDS, (c[3] - z_lo) / (z_hi - z_lo)) for c in cells]
n_axis = len(back_edges) + len(front_edges) + len(tick_segs)
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(c for c in [INK_MUTED] * len(back_edges))
    + tuple(cell_colors)
    + (INK_MUTED,) * (n_axis - len(back_edges))
    + (INK,)
    + tuple(c for c, _ in bar_slices),
    title_font_size=56,
    label_font_size=TEXT_PX,
    major_label_font_size=TEXT_PX,
    legend_font_size=TEXT_PX,
    value_font_size=TEXT_PX,
    stroke_width=4,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
)

# pygal fixes printed labels at 10px in its stylesheet; raise them to the tick size
label_css = f"inline:.text-overlay text.label {{font-size: {TEXT_PX}px !important; fill: {INK} !important;}}"
chart = pygal.XY(
    css=["file://style.css", "file://graph.css", label_css],
    style=style,
    width=CANVAS_W,
    height=CANVAS_H,
    title=TITLE,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(u_min - PAD_LEFT * px - half_u, u_min - PAD_LEFT * px - half_u + view_w * px),
    range=(v_max + PAD_TOP * px - view_h * px, v_max + PAD_TOP * px),
    margin=CANVAS_MARGIN,
    show_dots=False,
    stroke=True,
    print_labels=True,
    print_values=False,
)
chart._fill = lambda values: values  # a cell closes on itself instead of filling down to the axis

for edge in back_edges:
    chart.add("base", edge, show_dots=False)
for _, cx, cy, zm, ring in cells:
    text = f"x {cx:.2f} · y {cy:.2f} · z {zm:.2f}"
    chart.add(
        "surface",
        [{"value": pt, "formatter": lambda _, t=text: t, "node": {"r": 26, "opacity": 0}} for pt in ring],
        fill=True,
        show_dots=True,
        stroke_style={"width": 3},
    )
for edge in front_edges:
    chart.add("base", edge, show_dots=False)
for seg in tick_segs:
    chart.add("tick", seg, show_dots=False)
# pygal writes a label starting at its x and one text height below its y: shift both so each number is centred
chart.add(
    "axis labels",
    [
        {"value": (lu - (label_width(text) / 2 + LABEL_PUSH) * px, lv + LABEL_LIFT * px), "label": text}
        for lu, lv, text in labels
    ],
    stroke=False,
    show_dots=True,
    dots_size=0.1,
)
for _, ring in bar_slices:
    chart.add("color bar", ring, fill=True, show_dots=False, stroke_style={"width": 0.1})

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
