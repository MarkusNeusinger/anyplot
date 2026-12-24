""" anyplot.ai
line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the magnified window, its start and end on x and on y
ZOOM_X = (64.0, 80.0)
ZOOM_Y = (28.2, 33.0)
INSET_X = (0.585, 0.975)  # the inset's plot area as fractions of the main x range
INSET_Y = (0.43, 0.92)  # and of the main y range, in the empty upper right, room above for the x ticks
AXIS_PAD = 0.02  # pygal widens every axis range by this share of its span on each side
PLOT_AREA_PX = (2990, 1412)  # pygal's plot area on this canvas, to turn text offsets into data units
TICK_FONT = 40  # inset tick labels, printed by pygal as point values


def nice_ticks(lo, hi):
    """Round 1-2-5 tick values strictly inside (lo, hi), clear of both ends, and their decimals."""
    raw = (hi - lo) / 5
    mag = 10 ** np.floor(np.log10(raw))
    step = mag * min(m for m in (1, 2, 5, 10) if m * mag >= raw)
    ticks = np.arange(np.ceil(lo / step) * step, hi, step)
    ticks = ticks[(ticks > lo + 0.05 * (hi - lo)) & (ticks < hi - 0.05 * (hi - lo))]
    return ticks.tolist(), int(max(0, -np.floor(np.log10(step))))


def clip_segment(p, q, lo, hi):
    """Liang-Barsky: the part of segment p-q inside the box lo-hi, or None."""
    t0, t1 = 0.0, 1.0
    for k in (0, 1):
        d = q[k] - p[k]
        for num, den in ((p[k] - lo[k], -d), (hi[k] - p[k], d)):
            if den == 0 and num < 0:
                return None
            if den < 0:
                t0 = max(t0, num / den)
            elif den > 0:
                t1 = min(t1, num / den)
    if t0 > t1:
        return None
    return tuple(p[k] + t0 * (q[k] - p[k]) for k in (0, 1)), tuple(p[k] + t1 * (q[k] - p[k]) for k in (0, 1))


# Columns: set these to your table's column names
TIME = "Time after pouring (min)"  # role: x
TEMPERATURE = "Water temperature (°C)"  # role: y
MUG = "Mug"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("cooling.csv")
np.random.seed(42)
minutes = np.arange(0, 90.25, 0.25)
room = 21.0
mugs = {"Glass": (0.0275, 31.0), "Porcelain": (0.0258, 31.15), "Stoneware": (0.0240, 31.2)}
frames = []
for name, (rate, at_70) in mugs.items():
    curve = room + (at_70 - room) * np.exp(rate * (70 - minutes))
    probe = curve + np.random.normal(0, 0.06, minutes.size)
    frames.append(pd.DataFrame({MUG: name, TIME: minutes, TEMPERATURE: probe.round(2)}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
groups = df[MUG].dropna().unique().tolist()
x_lo, x_hi = df[TIME].min(), df[TIME].max()
y_pad = 0.05 * (df[TEMPERATURE].max() - df[TEMPERATURE].min())
y_lo, y_hi = df[TEMPERATURE].min() - y_pad, df[TEMPERATURE].max() + y_pad
box_x = [x_lo + f * (x_hi - x_lo) for f in INSET_X]
box_y = [y_lo + f * (y_hi - y_lo) for f in INSET_Y]
# One pixel of the plot area in data units, for placing the inset's tick labels beside its border
unit_x = (x_hi - x_lo) * (1 + 2 * AXIS_PAD) / PLOT_AREA_PX[0]
unit_y = (y_hi - y_lo) * (1 + 2 * AXIS_PAD) / PLOT_AREA_PX[1]
# Series order: the lines, their magnified copies, then the frame with connectors and the tick labels
series_colors = tuple(IMPRINT_PALETTE[: len(groups)]) * 2 + (INK_MUTED, INK_SOFT)

title = "Cooling Curves of Three Mugs · line-zoomed-inset · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=series_colors,
    value_colors=(INK_SOFT,) * len(series_colors),
    title_font_size=round(66 * min(1.0, 67 / len(title))),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=TICK_FONT,
    tooltip_font_size=36,
    stroke_width=6,
    opacity="1",
    opacity_hover="1",
)
# No guides: the main gridlines would run through the inset, which has no fill of its own in pygal
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=TIME,
    y_title=TEMPERATURE,
    xrange=(x_lo, x_hi),
    range=(y_lo, y_hi),
    show_dots=False,
    print_values=True,  # only the tick-label series has dots, so only it prints its values
    show_x_guides=False,
    show_y_guides=False,
    show_legend=len(groups) > 1,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(groups),
    legend_box_size=36,
    allow_interruptions=True,
    truncate_legend=-1,
    margin=40,
    x_value_formatter=lambda v: f"{v:g}",
    value_formatter=lambda v: f"{v:g}",
)


def to_box(point):
    """Map a point of the window onto the inset's box in main data units."""
    if point[0] is None:
        return point
    return (
        box_x[0] + (point[0] - ZOOM_X[0]) / (ZOOM_X[1] - ZOOM_X[0]) * (box_x[1] - box_x[0]),
        box_y[0] + (point[1] - ZOOM_Y[0]) / (ZOOM_Y[1] - ZOOM_Y[0]) * (box_y[1] - box_y[0]),
    )


magnified = []
for group in groups:
    rows = df[df[MUG] == group].dropna(subset=[TIME, TEMPERATURE]).sort_values(TIME)
    points = list(zip(rows[TIME].astype(float), rows[TEMPERATURE].astype(float), strict=True))
    chart.add(group, points)
    # Clip every segment at the window, so a line runs from border to border and is cut off there
    path, last = [], None
    for p, q in pairwise(points):
        piece = clip_segment(p, q, (ZOOM_X[0], ZOOM_Y[0]), (ZOOM_X[1], ZOOM_Y[1]))
        if piece is None:
            continue
        if piece[0] != last:
            path += [(None, None), piece[0]] if path else [piece[0]]
        path.append(piece[1])
        last = piece[1]
    magnified.append([to_box(point) for point in path])
for group, path in zip(groups, magnified, strict=True):
    chart.add(None, path, formatter=lambda p, g=group: f"{g}: {p[1]:.2f} °C at {p[0]:.2f} min")

# Frame around the window, two connectors from its lower corners, and the inset's border, in one muted tone
frame = [(ZOOM_X[0], ZOOM_Y[0]), (ZOOM_X[1], ZOOM_Y[0]), (ZOOM_X[1], ZOOM_Y[1]), (ZOOM_X[0], ZOOM_Y[1])]
border = [to_box(corner) for corner in frame]
gap = (None, None)
outline = frame + [frame[0], gap, frame[0], border[0], gap, frame[1], border[1], gap] + border + [border[0]]
chart.add(None, outline, stroke_style={"width": 3.5}, formatter=lambda p: f"{p[0]:.2f}, {p[1]:.2f}")

# Inset tick labels: pygal prints a value TICK_FONT px right of and 1.33 TICK_FONT px below its point
# The x tick labels go along the inset's top edge, clear of the connectors that leave its lower corners
x_ticks, x_decimals = nice_ticks(*ZOOM_X)
y_ticks, y_decimals = nice_ticks(*ZOOM_Y)
tick_labels = []
for tick in x_ticks:
    text = f"{tick:.{x_decimals}f}"
    left = to_box((tick, ZOOM_Y[0]))[0] - (TICK_FONT + 0.3 * TICK_FONT * len(text)) * unit_x
    tick_labels.append({"value": (left, box_y[1] + 1.65 * TICK_FONT * unit_y), "formatter": lambda _, s=text: s})
for tick in y_ticks:
    text = f"{tick:.{y_decimals}f}"
    left = box_x[0] - (TICK_FONT * (1.6 + 0.6 * len(text))) * unit_x
    tick_labels.append(
        {"value": (left, to_box((ZOOM_X[0], tick))[1] + TICK_FONT * unit_y), "formatter": lambda _, s=text: s}
    )
chart.add(None, tick_labels, stroke=False, show_dots=True, dots_size=0)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
