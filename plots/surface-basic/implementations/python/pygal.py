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

import cairosvg  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for fields (cells that fill the plot), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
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
AZIMUTH = np.radians(35)  # view rotation about the vertical axis
ELEVATION = np.radians(32)  # oblique angle: peaks and valleys both visible
Z_SCALE = 3.0  # drawn height of one z unit, in x/y grid units
CANVAS_W, CANVAS_H = 3200, 1800
PLOT_W, PLOT_H = 3037, 1623  # pixel size of pygal's plot area on this canvas; data coordinates below are pixels in it
LEFT_RES, RIGHT_RES, TOP_RES, BOTTOM_RES = 190, 330, 75, 150  # room for z ticks, color bar, z title, x/y names
TICK_LEN, TICK_GAP, FONT = 26, 16, 44  # tick mark length, gap to its number, tick label size in px
BAR_W, BAR_GAP, BAR_STEPS = 64, 120, 64  # color bar width, gap to the surface, number of color steps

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
X, Y = np.meshgrid(x, y)
Z = Zt.to_numpy(float)
x_lo, x_hi, y_lo, y_hi = x.min(), x.max(), y.min(), y.max()


def nice_ticks(lo, hi, extend=False):
    """Round tick values (1, 2 or 5 times a power of ten), about five of them; extend=True covers [lo, hi]."""
    raw = (hi - lo) / 4
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 5)), key=lambda s: abs(s - raw))
    first, last = (
        (math.floor(lo / step), math.ceil(hi / step)) if extend else (math.ceil(lo / step), math.floor(hi / step))
    )
    return [k * step for k in range(first, last + 1)]


def fmt(v):
    """Tick text without trailing zeros and without a negative zero."""
    return f"{round(v, 6) + 0:g}"


z_ticks = nice_ticks(np.nanmin(Z), np.nanmax(Z), extend=True)
z_floor, z_top = z_ticks[0], z_ticks[-1]
x_ticks, y_ticks = nice_ticks(x_lo, x_hi), nice_ticks(y_lo, y_hi)


def project(px, py, pz):
    """Oblique projection of data coordinates onto the screen plane, in grid units."""
    xr = px * np.cos(AZIMUTH) - py * np.sin(AZIMUTH)
    depth = px * np.sin(AZIMUTH) + py * np.cos(AZIMUTH)
    return xr, depth * np.sin(ELEVATION) + pz * Z_SCALE * np.cos(ELEVATION)


U, V = project(X, Y, Z)
corners = [(x_lo, y_lo), (x_hi, y_lo), (x_hi, y_hi), (x_lo, y_hi)]
base_uv = [project(cx, cy, z_floor) for cx, cy in corners]
left = min(range(4), key=lambda c: base_uv[c][0])
zx, zy = corners[left]
z_axis_top_uv = project(zx, zy, z_top)

# Scale and placement: the drawing (surface, base, z axis) fills the plot area from the title down
cells = [(i, j) for i in range(Z.shape[0] - 1) for j in range(Z.shape[1] - 1)]
u_all = np.concatenate([U[np.isfinite(U)], [p[0] for p in base_uv]])
v_all = np.concatenate([V[np.isfinite(V)], [p[1] for p in base_uv], [z_axis_top_uv[1]]])
u_min, u_max, v_min, v_max = u_all.min(), u_all.max(), v_all.min(), v_all.max()
scale = min((PLOT_W - LEFT_RES - RIGHT_RES) / (u_max - u_min), (PLOT_H - TOP_RES - BOTTOM_RES) / (v_max - v_min))
origin_u = (PLOT_W - (LEFT_RES + scale * (u_max - u_min) + RIGHT_RES)) / 2 + LEFT_RES


def to_px(u, v):
    """Grid units to pixels of the plot area (origin bottom left, y up)."""
    return origin_u + scale * (u - u_min), PLOT_H - TOP_RES - scale * (v_max - v)


def seg(p, q):
    return [to_px(*p), to_px(*q)]


def label_at(anchor, direction, text):
    """A label centred beyond a pixel point: clear of it by TICK_GAP along the unit direction."""
    w, h = 0.56 * FONT * len(text), 0.72 * FONT
    reach = abs(direction[0]) * w / 2 + abs(direction[1]) * h / 2
    # pygal draws a printed label FONT px right of and below its point, so the point is moved back by that much
    return {
        "value": (
            anchor[0] + direction[0] * (TICK_GAP + reach) - FONT,
            anchor[1] + direction[1] * (TICK_GAP + reach) + FONT,
        ),
        "label": text,
    }


# Series in drawing order: (title, points, color, options)
series = []

# Base box, drawn first so the surface hides its back edges
base_px = [to_px(*p) for p in base_uv]
series.append(("base", [*base_px, base_px[0]], INK_MUTED, {"show_dots": False}))

# Surface: one filled four-cornered cell per grid square, far cells first, colored by its mean height
z_span = z_top - z_floor
cell_list = []
for i, j in cells:
    corner_idx = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
    zc = np.mean([Z[c] for c in corner_idx])
    if not np.isfinite(zc):
        continue
    cx = float(np.mean([X[c] for c in corner_idx]))
    cy = float(np.mean([Y[c] for c in corner_idx]))
    depth = cx * np.sin(AZIMUTH) + cy * np.cos(AZIMUTH)
    pts = [to_px(U[c], V[c]) for c in corner_idx]
    cell_list.append((depth, cx, cy, float(zc), [*pts, pts[0]]))
cell_list.sort(key=lambda c: -c[0])
for _, _, _, zc, pts in cell_list:
    series.append(("cell", pts, ramp_color(SEQ_FIELDS, (zc - z_floor) / z_span), {"fill": True, "show_dots": False}))

# z axis at the left corner with ticks, numbers beside them and the axis name above
labels = []
z_bottom_px, z_top_px = to_px(*project(zx, zy, z_floor)), to_px(*z_axis_top_uv)
series.append(("z axis", [z_bottom_px, z_top_px], INK_MUTED, {"show_dots": False}))
for zt in z_ticks:
    p = to_px(*project(zx, zy, zt))
    series.append(("z tick", [p, (p[0] - TICK_LEN, p[1])], INK_MUTED, {"show_dots": False}))
    labels.append(label_at((p[0] - TICK_LEN, p[1]), (-1.0, 0.0), fmt(zt)))
labels.append(label_at(z_top_px, (0.0, 1.0), Z_COL))


def edge_ticks(fixed_is_y, ticks, name):
    """Ticks on a front edge of the base, pointing away from the box, with their numbers and the axis name."""
    mid = project(*((np.mean([x_lo, x_hi]), y_lo) if fixed_is_y else (x_lo, np.mean([y_lo, y_hi]))), z_floor)
    for t in ticks:
        uv = project(*((t, y_lo) if fixed_is_y else (x_lo, t)), z_floor)
        ahead = project(*((t + 1, y_lo) if fixed_is_y else (x_lo, t + 1)), z_floor)
        d = np.array(to_px(*ahead)) - np.array(to_px(*uv))
        n = np.array([d[1], -d[0]]) / np.hypot(*d)
        n = n if n[1] < 0 else -n  # pixel y points up here, so outward means downward
        p = np.array(to_px(*uv))
        series.append((f"{name} tick", [tuple(p), tuple(p + n * TICK_LEN)], INK_MUTED, {"show_dots": False}))
        labels.append(label_at(tuple(p + n * TICK_LEN), tuple(n), fmt(t)))
        edge_n = n
    p = np.array(to_px(*mid)) + edge_n * (TICK_LEN + 2 * TICK_GAP + 0.72 * FONT + 10)
    labels.append(label_at(tuple(p), tuple(edge_n), name))


edge_ticks(True, x_ticks, X_COL)
edge_ticks(False, y_ticks, Y_COL)

# Color bar right of the surface: filled steps of the same ramp, square ends, ticks at the z ticks
surf_right = to_px(u_max, 0)[0]
bar_x0 = surf_right + BAR_GAP
bar_h = z_top_px[1] - z_bottom_px[1]
bar_y0 = z_bottom_px[1]
step_h = bar_h / BAR_STEPS
for k in range(BAR_STEPS):
    lo_y = bar_y0 + k * step_h - (0.6 if k else 0)  # overlap the step below so no seam shows
    hi_y = bar_y0 + (k + 1) * step_h
    rect = [(bar_x0, lo_y), (bar_x0 + BAR_W, lo_y), (bar_x0 + BAR_W, hi_y), (bar_x0, hi_y), (bar_x0, lo_y)]
    series.append(("bar", rect, ramp_color(SEQ_FIELDS, (k + 0.5) / BAR_STEPS), {"fill": True, "show_dots": False}))
for zt in z_ticks:
    ty = bar_y0 + (zt - z_floor) / z_span * bar_h
    series.append(("bar tick", [(bar_x0 + BAR_W, ty), (bar_x0 + BAR_W + 14, ty)], INK_MUTED, {"show_dots": False}))
    labels.append(label_at((bar_x0 + BAR_W + 14, ty), (1.0, 0.0), fmt(zt)))
labels.append(label_at((bar_x0 + BAR_W / 2, bar_y0 + bar_h), (0.0, 1.0), Z_COL))

series.append(("labels", labels, INK, {"stroke": False, "show_dots": True, "dots_size": 0.1}))

# Hover: an invisible dot on every cell whose tooltip gives its x, y and z, in the same far-to-near order
hover = [
    {
        "value": tuple(np.mean(pts[:4], axis=0)),
        "formatter": lambda _, t=f"x = {cx:.2f}, y = {cy:.2f}, z = {zc:.2f}": t,
        "node": {"r": 0.5 * scale * 0.55, "opacity": 0},
    }
    for _, cx, cy, zc, pts in cell_list
]
series.append(("cell values", hover, INK, {"stroke": False, "show_dots": True}))

# Style: series colors follow the add() order
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(s[2] for s in series),
    title_font_size=56,
    label_font_size=FONT,
    major_label_font_size=FONT,
    legend_font_size=FONT,
    value_font_size=FONT,
    value_colors=(INK,) * len(series),
    stroke_width=3,
    opacity=1.0,
    opacity_hover=1.0,
)

# pygal fixes printed labels at 10px in its stylesheet; raise them to the tick size
label_css = (
    f"inline:.text-overlay text.label {{font-size: {FONT}px !important; fill: {INK} !important; text-anchor: middle;}}"
)
chart = pygal.XY(
    css=["file://style.css", "file://graph.css", label_css],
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
    margin=20,
    show_dots=False,
    stroke=True,
    print_labels=True,
    print_values=False,
)
chart._fill = lambda values: values  # a cell closes on itself instead of filling down to the axis

for name, pts, _, options in series:
    chart.add(
        name,
        pts,
        fill=options.get("fill", False),
        stroke=options.get("stroke", True),
        show_dots=options.get("show_dots", False),
        dots_size=options.get("dots_size", 2.5),
    )

# pygal prepares every point on each render, so render once and convert the same page to PNG
page = chart.render()
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(page)
cairosvg.svg2png(bytestring=page, write_to=f"plot-{THEME}.png")
