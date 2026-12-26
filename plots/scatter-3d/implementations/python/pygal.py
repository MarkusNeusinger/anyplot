"""anyplot.ai
scatter-3d: 3D Scatter Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os
import site
import sys

import numpy as np
import pandas as pd


sys.path.insert(0, site.getsitepackages()[0])

import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
SHADOW = "#B9B7AE" if THEME == "light" else "#4B4A45"  # faint gray floor shadows

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
AZIMUTH = np.radians(38)  # fixed oblique viewpoint: turn about the vertical axis
ELEVATION = np.radians(24)  # and tilt towards the viewer

# Columns: set these to your table's column names
SUGAR = "Sugar (°Brix)"  # role: x
ACIDITY = "Acidity (g/L)"  # role: y
FIRMNESS = "Firmness (kg/cm²)"  # role: z
VARIETY = "Variety"  # role: color

# Axis limits and tick step per axis: round ticks from end to end (widened if a table needs more room)
AXIS_LIMITS = {SUGAR: (10, 16, 2), ACIDITY: (3, 12, 3), FIRMNESS: (4, 9, 1)}

# Data: replace this block with your own table, for example df = pd.read_csv("apples.csv")
# Each variety is a thin layer of apples; its plane lies along the viewing direction, and the layers
# step towards more sugar and firmness and less acidity from Silverhill to Northcote to Amberley.
rng = np.random.default_rng(11)
cos_a, sin_a = np.cos(AZIMUTH), np.sin(AZIMUTH)
screen_x = np.array([cos_a, -sin_a, 0.0])
screen_y = np.array([sin_a * np.sin(ELEVATION), cos_a * np.sin(ELEVATION), np.cos(ELEVATION)])
normal = screen_x + 0.5 * screen_y
normal /= np.linalg.norm(normal)
along_view = np.cross(screen_x, screen_y)
along_view /= np.linalg.norm(along_view)
along_layer = np.cross(normal, along_view)
limits = np.array([AXIS_LIMITS[c][:2] for c in (SUGAR, ACIDITY, FIRMNESS)], dtype=float)
frames = []
for name, step in {"Amberley": 1.0, "Northcote": 0.0, "Silverhill": -1.0}.items():
    n = 40
    unit = (
        0.5
        + (0.24 * step + rng.normal(0, 0.012, n))[:, None] * normal
        + rng.uniform(-0.3, 0.3, n)[:, None] * along_view
        + rng.uniform(-0.3, 0.3, n)[:, None] * along_layer
    )
    values = limits[:, 0] + np.clip(unit, 0.02, 0.98) * (limits[:, 1] - limits[:, 0])
    frames.append(
        pd.DataFrame(
            {
                SUGAR: values[:, 0].round(2),
                ACIDITY: values[:, 1].round(2),
                FIRMNESS: values[:, 2].round(2),
                VARIETY: name,
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
axes_cols = [SUGAR, ACIDITY, FIRMNESS]
data = df.dropna(subset=axes_cols)
lo, hi, ticks = [], [], []
for col in axes_cols:
    start, stop, step = AXIS_LIMITS[col]
    span = max(stop, data[col].max()) - min(start, data[col].min())
    if span / step > 8:  # other units: keep the ticks round and few
        step *= 10 ** np.ceil(np.log10(span / step / 8))
    start = min(start, np.floor(data[col].min() / step) * step)
    stop = max(stop, np.ceil(data[col].max() / step) * step)
    lo.append(start)
    hi.append(stop)
    ticks.append(np.arange(start, stop + step / 2, step))
lo, hi = np.array(lo, dtype=float), np.array(hi, dtype=float)
decimals = [0 if float(AXIS_LIMITS[col][2]).is_integer() else 1 for col in axes_cols]


def project(points):
    """Orthographic projection of unit-cube coordinates to (screen x, screen y, depth)."""
    u = np.atleast_2d(np.asarray(points, dtype=float))
    c, s = np.cos(AZIMUTH), np.sin(AZIMUTH)
    depth = s * u[:, 0] + c * u[:, 1]
    return c * u[:, 0] - s * u[:, 1], u[:, 2] * np.cos(ELEVATION) + depth * np.sin(ELEVATION), depth


def screen(points):
    sx, sy, _ = project(points)
    return list(zip(sx.tolist(), sy.tolist(), strict=True))


# the floor corner farthest from the viewer anchors the two back walls
corners = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float)
bx, by = corners[np.argmax(project(np.column_stack([corners, np.zeros(4)]))[2])]
fx, fy = 1 - bx, 1 - by  # the front corner, opposite the back corner
tick_units = [(t - a) / (b - a) for t, a, b in zip(ticks, lo, hi, strict=True)]
tx, ty, tz = tick_units

grid_lines = []
for g in tz:
    grid_lines.append(screen([[bx, by, g], [fx, by, g]]))  # wall behind the x axis
    grid_lines.append(screen([[bx, by, g], [bx, fy, g]]))  # wall behind the y axis
for g in tx:
    grid_lines.append(screen([[g, by, 0], [g, by, 1]]))
    grid_lines.append(screen([[g, 0, 0], [g, 1, 0]]))  # floor grid
for g in ty:
    grid_lines.append(screen([[bx, g, 0], [bx, g, 1]]))
    grid_lines.append(screen([[0, g, 0], [1, g, 0]]))
frame_lines = [
    screen([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 0]]),  # floor outline
    screen([[bx, by, 0], [bx, by, 1]]),  # back vertical edge
    screen([[fx, by, 1], [bx, by, 1], [bx, fy, 1]]),  # top edges of the back walls
]

# Axis edges sit on the open front of the floor: x runs along y=fy, y along x=fx, z on the front-left vertical
x_edge_y, y_edge_x = fy, fx
tick_labels = []
for g, value in zip(tx, ticks[0], strict=True):
    (px, py), *_ = screen([[g, x_edge_y, 0]])
    # at the shared front corner the x label leans right, along its own edge
    tick_labels.append(((px + (0.05 if g == fx else 0.0), py - 0.07), f"{value:.{decimals[0]}f}"))
for g, value in zip(ty, ticks[1], strict=True):
    (px, py), *_ = screen([[y_edge_x, g, 0]])
    # and the acidity label leans left, so both axes keep a value at their front end
    tick_labels.append(((px - (0.05 if g == fy else 0.0), py - 0.07), f"{value:.{decimals[1]}f}"))
for g, value in zip(tz, ticks[2], strict=True):
    (px, py), *_ = screen([[1 - bx, by, g]])
    tick_labels.append(((px - 0.06, py), f"{value:.{decimals[2]}f}"))
axis_titles = [
    (screen([[0.5, x_edge_y, 0]])[0], SUGAR, (0.0, -0.17)),
    (screen([[y_edge_x, 0.5, 0]])[0], ACIDITY, (0.0, -0.17)),
    (screen([[1 - bx, by, 0.5]])[0], FIRMNESS.split(" ")[0], (-0.22, 0.03)),
    (screen([[1 - bx, by, 0.5]])[0], FIRMNESS.split(" ")[1], (-0.22, -0.03)),
]

# Style: series colours in drawing order (grid, shadows, varieties, frame, labels)
n_groups = data[VARIETY].nunique()
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(INK_MUTED, SHADOW) + tuple(IMPRINT_PALETTE[:n_groups]) + (INK_SOFT, INK_SOFT),
    title_font_size=60,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=48,
    value_font_size=44,
    tooltip_font_size=40,
    value_colors=(INK_SOFT,),
    opacity=0.72,
    opacity_hover=1.0,
    stroke_width=3,
)

# only the apples answer the hover: grid, shadows, frame and labels ignore the pointer
quiet = [0, 1] + [2 + n_groups, 3 + n_groups]
quiet_css = ", ".join(f".serie-{i}" for i in quiet) + " {pointer-events: none}"


def joined(lines):
    """Several polylines as one series, separated by gaps."""
    out = []
    for line in lines:
        out += line + [None]
    return out[:-1]


chart = pygal.XY(
    width=2400,
    height=2400,
    style=style,
    title="Apple Varieties · scatter-3d · python · pygal · anyplot.ai",
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    show_minor_x_labels=False,
    show_minor_y_labels=False,
    legend_at_bottom=True,
    legend_box_size=34,
    dots_size=11,
    stroke=False,
    print_labels=True,
    print_values=False,
    legend_at_bottom_columns=4,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.text-overlay .label {{text-anchor: middle; font-size: 44px !important; fill: {INK} !important}}",
        f"inline:{quiet_css}",
    ],
    x_title=None,
    margin_top=30,
    margin_bottom=40,
    include_x_axis=False,
    show_x_axis_line=False,
    truncate_legend=-1,
)
chart.xrange = (-0.9, 0.94)
chart.range = (-0.18, 1.52)

# 3D frame, pane grid first so that everything else lies on top (series without a legend entry)
chart.add(
    None,
    joined(grid_lines),
    stroke=True,
    fill=False,
    show_dots=False,
    allow_interruptions=True,
    stroke_style={"width": 1.5, "dasharray": "6,10"},
)

# floor shadow: the drop of every apple onto the floor
shadow_units = (data[axes_cols].to_numpy() - lo) / (hi - lo) * [1, 1, 0]
chart.add(None, screen(shadow_units), stroke=False, dots_size=11)

# one series per variety: each marker sits at its own projected x, y, z value, far apples first
for name, group in data.groupby(VARIETY, sort=False):
    units = (group[axes_cols].to_numpy() - lo) / (hi - lo)
    sx, sy, depth = project(units)
    points = []
    for i in np.argsort(-depth):
        sugar, acidity, firmness = group[axes_cols].to_numpy()[i]
        text = f"{SUGAR} {sugar:.1f} · {ACIDITY} {acidity:.1f} · {FIRMNESS} {firmness:.1f}"
        points.append({"value": (float(sx[i]), float(sy[i])), "formatter": lambda _, t=text: t})
    chart.add(str(name), points)

chart.add(
    None,
    joined(frame_lines),
    stroke=True,
    fill=False,
    show_dots=False,
    allow_interruptions=True,
    stroke_style={"width": 3.5},
)

# tick values and axis titles ride on invisible points as printed labels
labels = tick_labels + [((px + dx, py + dy), text) for (px, py), text, (dx, dy) in axis_titles]
chart.add(
    None,
    [{"value": pos, "label": text} for pos, text in labels],
    stroke=False,
    dots_size=0.01,
    print_labels=True,
    print_values=False,
)

# Save
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
