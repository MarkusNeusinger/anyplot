"""anyplot.ai
circos-basic: Circos Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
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
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_RGB = "26,26,23" if THEME == "light" else "240,239,232"

# Imprint palette: all eight positions, one per room in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SIZE = 2400  # square canvas in pixels
RING_PX = SIZE * 0.70 / 2  # radius of the outer ring in pixels: a true circle, 70 % of the canvas width
PAD = 1.04  # pygal pads its plot box by 4 % around the ranges it is given
PLOT_TOP = 74  # pixels that the title takes above pygal's plot area (measured)
CENTER_Y = 1110  # canvas row of the circle's centre
GAP = 0.09  # radians of empty ring between two neighbouring rooms
RING0, RIBBON_R, BAND0, BAND1 = 0.93, 0.76, 0.80, 0.90  # radii in units of the outer radius
FULL_BAR = 30  # minutes that fill a whole bar of the inner track
RIBBON_ALPHA = 0.62
NAME_FONT, VALUE_FONT = 44, 50  # names and captions share one size; pygal offsets every printed label by the value font
NAME_GAP = 70  # pixels between the ring and a room's name
HIT_PX = 24  # radius of the invisible hover targets
CAPTIONS = [
    ("Ribbon ends: visitors leaving that room in a day · color: the room that sends more", 2190),
    (f"Inner bars: average minutes in the room, full bar = {FULL_BAR}", 2270),
]  # (text, canvas row of its baseline)


def polar(radius, theta):
    """Point at a radius and a clockwise angle counted from 12 o'clock."""
    return (radius * math.sin(theta), radius * math.cos(theta))


def arc(radius, a0, a1, steps):
    return [polar(radius, a0 + (a1 - a0) * k / steps) for k in range(steps + 1)]


def bezier(p, q, steps=40):
    """Quadratic curve from p to q that bends through the centre of the circle."""
    return [
        ((1 - k / steps) ** 2 * p[0] + (k / steps) ** 2 * q[0], (1 - k / steps) ** 2 * p[1] + (k / steps) ** 2 * q[1])
        for k in range(steps + 1)
    ]


def sector(r0, r1, a0, a1):
    outline = arc(r1, a0, a1, 48) + arc(r0, a1, a0, 48)
    return outline + [outline[0]]


def rgba(hex_color, alpha):
    r, g, b = (int(hex_color[k : k + 2], 16) for k in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


# Columns: set these to your table's column names
SOURCE = "From room"  # role: source
TARGET = "To room"  # role: target
VALUE = "Visitors"  # role: value
MINUTES = "Average minutes"  # role: track_data

# Data: replace this block with your own table, for example df = pd.read_csv("walks.csv")
df = pd.DataFrame(
    {
        SOURCE: ["Fossils"] * 5
        + ["Minerals"] * 4
        + ["Ships"] * 4
        + ["Maps"] * 4
        + ["Clocks"] * 4
        + ["Textiles"] * 4
        + ["Ceramics"] * 3
        + ["Coins"] * 4,
        TARGET: ["Minerals", "Ships", "Maps", "Textiles", "Coins", "Fossils", "Ships", "Clocks", "Ceramics"]
        + ["Fossils", "Minerals", "Maps", "Coins", "Fossils", "Ships", "Clocks", "Textiles"]
        + ["Minerals", "Maps", "Textiles", "Coins", "Fossils", "Maps", "Clocks", "Ceramics"]
        + ["Minerals", "Textiles", "Coins", "Fossils", "Ships", "Clocks", "Ceramics"],
        VALUE: [280, 220, 60, 80, 45, 150, 120, 75, 190, 90, 260, 240, 50, 110, 130, 170, 105, 55, 95, 200]
        + [40, 125, 65, 140, 230, 310, 115, 180, 70, 85, 160, 100],
        MINUTES: [24] * 5 + [16] * 4 + [27] * 4 + [9] * 4 + [12] * 4 + [19] * 4 + [7] * 3 + [14] * 4,
    }
)

# Plot: reads only df and the constants above
rooms = list(dict.fromkeys(df[SOURCE].tolist() + df[TARGET].tolist()))
n = len(rooms)
index = {room: i for i, room in enumerate(rooms)}
color = {room: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, room in enumerate(rooms)}
ends_sum = pd.concat([df.groupby(SOURCE)[VALUE].sum(), df.groupby(TARGET)[VALUE].sum()]).groupby(level=0).sum()
size = ends_sum.reindex(rooms)  # an arc is as long as the ribbon ends on it
rad_per_visitor = (2 * math.pi - n * GAP) / size.sum()
start = {}
angle = GAP / 2
for room in rooms:
    start[room] = angle
    angle += size[room] * rad_per_visitor + GAP
end = {room: start[room] + size[room] * rad_per_visitor for room in rooms}
minutes = df.groupby(SOURCE)[MINUTES].mean().reindex(rooms).fillna(0)

# Ribbon ends sit side by side on an arc, ordered by where the partner room is; for one partner the
# end leaving the room comes first, so the two ribbons of a pair run side by side without crossing
ends = {room: [] for room in rooms}
for row, (src, dst) in enumerate(zip(df[SOURCE], df[TARGET], strict=True)):
    ends[src].append((row, "s", (index[dst] - index[src]) % n))
    ends[dst].append((row, "t", (index[src] - index[dst]) % n))
slot = {}
for room in rooms:
    cursor = start[room]
    for row, side, _ in sorted(ends[room], key=lambda e: (-e[2], e[1] != "s")):
        width = df[VALUE].iloc[row] * rad_per_visitor
        slot[(row, side)] = (cursor, cursor + width)
        cursor += width
sent = dict(zip(zip(df[SOURCE], df[TARGET], strict=True), df[VALUE], strict=True))

polygons = []  # (outline, fill colour)
hits = []  # invisible hover targets: ((x, y), tooltip text)

# Pale band of the inner track, one piece per room, then the bars that grow from its inner edge
band = []
for room in rooms:
    band += sector(BAND0, BAND1, start[room], end[room]) + [None]
polygons.append((band[:-1], f"rgba({INK_RGB},0.13)"))
for room in rooms:
    top = BAND0 + (BAND1 - BAND0) * min(minutes[room] / FULL_BAR, 1)
    polygons.append((sector(BAND0, top, start[room], end[room]), color[room]))
    middle = polar((BAND0 + top) / 2, (start[room] + end[room]) / 2)
    hits.append((middle, f"{room}: {minutes[room]:.0f} minutes on average"))

# One filled ribbon per row, as wide at its target as at its source; both directions of a pair take the
# colour of the room that sends more of the two
for row, (src, dst, visitors) in enumerate(zip(df[SOURCE], df[TARGET], df[VALUE], strict=True)):
    (s0, s1), (t0, t1) = slot[(row, "s")], slot[(row, "t")]
    out = bezier(polar(RIBBON_R, s1), polar(RIBBON_R, t0))
    back = bezier(polar(RIBBON_R, t1), polar(RIBBON_R, s0))
    outline = arc(RIBBON_R, s0, s1, 12) + out + arc(RIBBON_R, t0, t1, 12) + back
    sender = dst if sent.get((dst, src), 0) > visitors else src
    polygons.append((outline + [outline[0]], rgba(color[sender], RIBBON_ALPHA)))
    hits.append((out[8], f"{src} → {dst}: {visitors:,} visitors"))

# The outer ring, one arc per room
for room in rooms:
    polygons.append((sector(RING0, 1.0, start[room], end[room]), color[room]))

# Room names stand level beside their arcs: right of the ring, left of it, or above and below it
names = {"start": [], "end": [], "middle": []}
for room in rooms:
    theta = (start[room] + end[room]) / 2
    ax, ay = polar(1 + NAME_GAP / RING_PX, theta)
    baseline = ay - NAME_FONT * (0.35 - 0.45 * math.cos(theta)) / RING_PX
    anchor = "start" if math.sin(theta) > 0.3 else "end" if math.sin(theta) < -0.3 else "middle"
    names[anchor].append({"value": (ax - VALUE_FONT / RING_PX, baseline + VALUE_FONT / 3 / RING_PX), "label": room})
captions = [
    {"value": (-VALUE_FONT / RING_PX, (CENTER_Y - row + VALUE_FONT / 3) / RING_PX), "label": text}
    for text, row in CAPTIONS
]

# Series: filled shapes first, then the texts, then the hover targets; one colour entry each
text_series = [(list(points), "") for points in names.values()] + [(captions, "")]
n_shapes = len(polygons)
colors = [fill for _, fill in polygons] + [INK] * len(text_series) + [INK]

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=tuple(colors),
    title_font_size=64,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=40,
    value_font_size=VALUE_FONT,
    value_label_font_size=NAME_FONT,
    value_colors=tuple([INK] * (n_shapes + len(text_series) + 1)),
    tooltip_font_size=40,
    opacity="1",
    dot_opacity="0",
    stroke_opacity="0",
    stroke_opacity_hover="0",
)

plot_height = SIZE - PLOT_TOP
x_span = SIZE / (RING_PX * PAD)  # data units across the canvas width
y_span = plot_height / (RING_PX * PAD)
y_mid = (CENTER_Y - PLOT_TOP - plot_height / 2) / RING_PX
chart = pygal.XY(
    style=style,
    width=SIZE,
    height=SIZE,
    title="circos-basic · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(-x_span / 2, x_span / 2),
    range=(y_mid - y_span / 2, y_mid + y_span / 2),
    print_labels=True,
    margin=0,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.text-overlay .serie-{n_shapes} text.label {{ text-anchor: start; }}",
        f"inline:.text-overlay .serie-{n_shapes + 1} text.label {{ text-anchor: end; }}",
        f"inline:.text-overlay .serie-{n_shapes + 2} text.label {{ text-anchor: middle; }}",
        f"inline:.text-overlay .serie-{n_shapes + 3} text.label {{ text-anchor: middle; }}",
    ],
)
for outline, _ in polygons:
    chart.add(None, outline, show_dots=False, allow_interruptions=True, fill=True, stroke_style={"width": 0})
for points, _ in text_series:
    chart.add(None, points, stroke=False, dots_size=0)
chart.add(
    None,
    [{"value": point, "formatter": lambda _, text=text: text} for point, text in hits],
    stroke=False,
    dots_size=HIT_PX,
)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
