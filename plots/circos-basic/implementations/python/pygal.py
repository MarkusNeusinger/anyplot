""" anyplot.ai
circos-basic: Circos Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import math
import os
import sys

import pandas as pd


# This file is named pygal.py: keep its own directory off sys.path so the real package imports
sys.path = [p for p in sys.path if p not in ("", ".")]

import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per room in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAP = 0.09  # radians of empty ring between two neighbouring rooms
RIBBON_ALPHA = 0.6  # translucency of the ribbons, so that crossings stay readable
BAND_ALPHA = 0.22  # the pale full-scale band behind the inner bars
FULL_BAR = 30  # minutes that fill the band
RING_PX = 818  # pixels per data unit of radius on the 2400 x 2400 canvas (measured)
RING_WIDTH_PX = 44  # stroke width of the outer ring
LABEL_GAP_PX = 36  # clear gap between the outer edge of the ring and a room name

# Columns: set these to your table's column names
SOURCE = "From room"  # role: source
TARGET = "To room"  # role: target
VALUE = "Visitors"  # role: value
MINUTES = "Average minutes"  # role: track_data

# Data: replace this block with your own table, for example df = pd.read_csv("walks.csv")
flows = [
    ("Fossils", "Ships", 220, 22),
    ("Fossils", "Minerals", 150, 22),
    ("Fossils", "Maps", 90, 22),
    ("Fossils", "Armor", 60, 22),
    ("Ships", "Fossils", 130, 27),
    ("Ships", "Textiles", 180, 27),
    ("Ships", "Coins", 70, 27),
    ("Ships", "Clocks", 310, 27),
    ("Minerals", "Fossils", 200, 14),
    ("Minerals", "Clocks", 110, 14),
    ("Minerals", "Armor", 45, 14),
    ("Minerals", "Textiles", 85, 14),
    ("Textiles", "Minerals", 95, 18),
    ("Textiles", "Maps", 160, 18),
    ("Textiles", "Ships", 120, 18),
    ("Textiles", "Coins", 40, 18),
    ("Clocks", "Maps", 140, 9),
    ("Clocks", "Ships", 75, 9),
    ("Clocks", "Coins", 250, 9),
    ("Clocks", "Minerals", 55, 9),
    ("Maps", "Textiles", 105, 24),
    ("Maps", "Armor", 190, 24),
    ("Maps", "Fossils", 65, 24),
    ("Maps", "Clocks", 85, 24),
    ("Coins", "Armor", 170, 7),
    ("Coins", "Clocks", 135, 7),
    ("Coins", "Fossils", 50, 7),
    ("Coins", "Minerals", 80, 7),
    ("Armor", "Coins", 115, 16),
    ("Armor", "Ships", 100, 16),
    ("Armor", "Textiles", 70, 16),
    ("Armor", "Maps", 125, 16),
]
df = pd.DataFrame(flows, columns=[SOURCE, TARGET, VALUE, MINUTES])

# Plot: reads only df and the constants above
rooms = list(dict.fromkeys(df[SOURCE].tolist() + df[TARGET].tolist()))
n = len(rooms)
index = {name: i for i, name in enumerate(rooms)}
color_of = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(rooms)}
size = (df.groupby(SOURCE)[VALUE].sum().add(df.groupby(TARGET)[VALUE].sum(), fill_value=0)).reindex(rooms)
minutes = df.groupby(SOURCE)[MINUTES].mean().reindex(rooms)
rad_per_unit = (2 * math.pi - n * GAP) / size.sum()  # arc length = visitors leaving plus visitors arriving
start = {}
angle = GAP / 2
for name in rooms:
    start[name] = angle
    angle += size[name] * rad_per_unit + GAP

R_RING, R_BAND0, R_BAND1, R_RIBBON = 1.0, 0.80, 0.93, 0.74
ring_edge = R_RING + RING_WIDTH_PX / 2 / RING_PX

# Ribbon end slots: ends on one room sit side by side, ordered by where the partner is, which limits crossings
ends = {name: [] for name in rooms}
for row, (src, dst) in enumerate(zip(df[SOURCE], df[TARGET], strict=True)):
    ends[src].append((row, "s", (index[dst] - index[src]) % n))
    ends[dst].append((row, "t", (index[src] - index[dst]) % n))
slot = {}
for name in rooms:
    cursor = start[name]
    for row, side, _ in sorted(ends[name], key=lambda e: -e[2]):
        width = df[VALUE].iloc[row] * rad_per_unit
        slot[(row, side)] = cursor + width / 2
        cursor += width


def polar(radius, theta):
    return (radius * math.cos(theta), radius * math.sin(theta))


def arc(radius, a0, a1, steps=40):
    return [polar(radius, a0 + (a1 - a0) * k / steps) for k in range(steps + 1)]


def with_alpha(hex_color, alpha):
    r, g, b = (int(hex_color[k : k + 2], 16) for k in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


series = []  # (hover text, points, color, stroke width px)
for name in rooms:
    a0 = start[name]
    a1 = a0 + size[name] * rad_per_unit
    series.append((f"{name}: {size[name]:.0f} visitors in and out", arc(R_RING, a0, a1), color_of[name], RING_WIDTH_PX))

band = []
for name in rooms:
    a0 = start[name] + 0.008
    band += arc((R_BAND0 + R_BAND1) / 2, a0, start[name] + size[name] * rad_per_unit - 0.008, 30) + [None]
series.append(("Full bar = 30 minutes", band[:-1], with_alpha(INK_MUTED, BAND_ALPHA), (R_BAND1 - R_BAND0) * RING_PX))

for name in rooms:
    top = R_BAND0 + (R_BAND1 - R_BAND0) * minutes[name] / FULL_BAR
    a0 = start[name] + 0.008
    pts = arc((R_BAND0 + top) / 2, a0, start[name] + size[name] * rad_per_unit - 0.008, 30)
    series.append((f"{name}: {minutes[name]:.0f} average minutes", pts, color_of[name], (top - R_BAND0) * RING_PX))

for row in range(len(df)):
    p0, p2 = polar(R_RIBBON, slot[(row, "s")]), polar(R_RIBBON, slot[(row, "t")])
    pts = []
    for k in range(41):
        t = k / 40
        pts.append(((1 - t) ** 2 * p0[0] + t**2 * p2[0], (1 - t) ** 2 * p0[1] + t**2 * p2[1]))
    px = df[VALUE].iloc[row] * rad_per_unit * R_RIBBON * RING_PX
    hover = f"{df[SOURCE].iloc[row]} → {df[TARGET].iloc[row]}: {df[VALUE].iloc[row]} visitors"
    series.append((hover, pts, with_alpha(color_of[df[SOURCE].iloc[row]], RIBBON_ALPHA), px))

# Room names stand level outside their arcs; pygal starts a label's text at its anchor, so the anchor is the box's left edge
TEXT_PX = 48  # label font size
CHAR_PX = 0.59 * TEXT_PX  # glyph advance of the monospace font
BASELINE_PX = 9  # pygal sets text on a baseline below its anchor; this moves the text centre onto the anchor


def clear_radius(c, s, half_w, half_h, clearance):
    """Radius along direction (c, s) where the text box first stays `clearance` px away from the ring centre."""
    r = clearance
    while math.hypot(max(abs(r * c) - half_w, 0), max(abs(r * s) - half_h, 0)) < clearance:
        r += 1
    return r


names = []
for name in rooms:
    mid = start[name] + size[name] * rad_per_unit / 2
    c, s = math.cos(mid), math.sin(mid)
    r = clear_radius(c, s, CHAR_PX * len(name) / 2, TEXT_PX * 0.35, ring_edge * RING_PX + LABEL_GAP_PX)
    x, y = polar(r / RING_PX, mid)
    names.append({"value": (x - CHAR_PX * len(name) / 2 / RING_PX, y - BASELINE_PX / RING_PX), "label": name})
captions = [
    "Ribbon width: visitors per day · color: the room they leave",
    "Inner bars: average minutes in the room, full bar = 30",
]
for k, text in enumerate(captions):
    names.append({"value": (-CHAR_PX * len(text) / 2 / RING_PX, -1.21 - 0.08 * k), "label": text})

colors = [s[2] for s in series] + [INK]
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(colors),
    title_font_size=64,
    value_label_font_size=TEXT_PX,
    value_colors=tuple([INK] * len(colors)),
    stroke_width="inherit",
    stroke_width_hover="inherit",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    dot_opacity="0",
)

view = 1.33  # half height in data units; the width is wider because pygal's plot area is not square
xview = 1.371
chart = pygal.XY(
    style=style,
    width=2400,
    height=2400,
    title="circos-basic · python · pygal · anyplot.ai",
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_legend=False,
    xrange=(-xview, xview),
    range=(-view, view),
    print_labels=True,
    margin=30,
)
for hover, pts, _color, px in series:
    chart.add(
        hover,
        pts,
        dots_size=14,
        allow_interruptions=True,
        stroke_style={"width": px, "linecap": "butt"},
        formatter=lambda _p: "",
    )
chart.add(None, names, stroke=False, dots_size=0)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
