"""anyplot.ai
rose-basic: Basic Rose Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-27
"""

import os
from math import cos, floor, log10, pi, sin

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "#D3D1C7" if THEME == "light" else "#4A4943"  # faint rings, below the wedges

# Imprint palette: all eight positions, first is the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_RINGS = 6  # at most this many rings, spaced at a round value
GAP = 0.03  # angular gap between neighbouring wedges, in radians
ARC_STEPS = 24  # points sampled along each wedge's outer arc
LABEL_PAD = 1.16  # month labels sit at this share of the outer ring radius
SPACING = 166  # pygal puts the title this far down from the top edge
MARGIN_SIDE, MARGIN_TOP, MARGIN_BOTTOM = 170, 0, 104  # make the plot box square under the one-line title
FONT = 56  # font size of month names and ring numbers
PX_PER_UNIT = 0.15  # approximate pixels per value unit, sizes the hover targets

# Columns: set these to your table's column names
MONTH = "Month"  # role: category
PORTIONS = "Portions sold"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("portions.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        PORTIONS: [620, 780, 1650, 2700, 4100, 5200, 5850, 5500, 3500, 1900, 850, 750],
    }
)


# Plot
n = len(df)
step = 2 * pi / n
values = df[PORTIONS].fillna(0)
magnitude = 10 ** floor(log10(values.max() / MAX_RINGS * 1.0001))
ring_step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude * MAX_RINGS >= values.max())
rings = [ring_step * k for k in range(1, int(-(-values.max() // ring_step)) + 1)]
ring_top = rings[-1]
reach = ring_top * LABEL_PAD * 1.06  # half-width of the square data range, room for the month labels


def polar(radius, angle):
    """Point at the angle (radians, clockwise from the top)."""
    return (radius * sin(angle), radius * cos(angle))


custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple([GRID] * len(rings) + [IMPRINT_PALETTE[0]] * (2 * n) + [INK, INK_MUTED]),
    title_font_size=50,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=FONT,
    value_label_font_size=FONT,
    value_colors=tuple([INK] * (len(rings) + 2 * n) + [INK, INK_MUTED]),
    tooltip_font_size=64,
    stroke_width=2,
    opacity=1,
    opacity_hover=1,
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="Ice Cream Portions Sold · rose-basic · python · pygal · anyplot.ai",
    fill=False,
    show_legend=False,
    show_dots=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(-reach, reach),
    range=(-reach, reach),
    margin_left=MARGIN_SIDE,
    margin_right=MARGIN_SIDE,
    margin_top=MARGIN_TOP,
    margin_bottom=MARGIN_BOTTOM,
    spacing=SPACING,
    print_labels=True,
)

for r in rings:
    chart.add(f"{r:,}", [polar(r, 2 * pi * k / 180) for k in range(181)], stroke_style={"width": 2})

for i, row in df.iterrows():
    center = i * step
    value = values[i]
    lo, hi = center - step / 2 + GAP / 2, center + step / 2 - GAP / 2
    arc = [polar(value, lo + (hi - lo) * k / ARC_STEPS) for k in range(ARC_STEPS + 1)]
    chart.add(str(row[MONTH]), [(0, 0)] + arc + [(0, 0)], fill=True, stroke_style={"width": 2})

for i, row in df.iterrows():
    center = i * step
    value = values[i]
    hits = [polar(value * f, center + step * o) for f in (0.5, 0.8) for o in (-0.22, 0, 0.22)]
    chart.add(
        str(row[MONTH]),
        hits,
        stroke=False,
        show_dots=True,
        dots_size=max(4, min(20, value * PX_PER_UNIT * 0.05)),
        formatter=lambda _, v=value: f"{v:,} portions",
    )

px = (
    2 * reach / (2400 - 2 * MARGIN_SIDE)
)  # data units per pixel; pygal starts a label FONT px right of and below its point


def label_point(text, x, y):
    """Data point whose label, drawn from there, ends up centred on (x, y)."""
    return {"value": (x - (FONT + len(text) * 0.3 * FONT) * px, y + FONT * px), "label": text}


chart.add(
    "Months",
    [label_point(m, *polar(ring_top * LABEL_PAD, i * step)) for i, m in enumerate(df[MONTH].astype(str))],
    stroke=False,
    show_dots=True,
    dots_size=0,
)
chart.add(
    "Rings",
    [label_point(f"{r:,}", -40 * px - len(f"{r:,}") * 0.3 * FONT * px, r + 0.9 * FONT * px) for r in rings],
    stroke=False,
    show_dots=True,
    dots_size=0,
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
