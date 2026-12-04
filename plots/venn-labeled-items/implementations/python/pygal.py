"""anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import importlib
import math
import os
import re
import sys

import numpy as np
import pandas as pd


# Drop the script directory from sys.path so the `pygal` package resolves, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
pygal = importlib.import_module("pygal")
Style = importlib.import_module("pygal.style").Style
cairosvg = importlib.import_module("cairosvg")


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per circle in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout of a symmetric three-circle Venn on the 2400 x 2400 canvas
SIZE = 2400
MARGIN = 20  # pygal margin around the plot area
TITLE_BAND = 120  # two-line title above the plot area
X_HALF = 2.0  # x runs from -X_HALF to X_HALF
PX_PER_UNIT = (SIZE - 2 * MARGIN) / (2 * X_HALF)
Y_HALF = (SIZE - TITLE_BAND - MARGIN) / PX_PER_UNIT / 2  # equal px per unit on both axes
RADIUS = 1.0
SPREAD = 1.1  # distance between circle centers in radii
ITEM_PX = 40  # item text size
FOCAL_PX = 46  # items in all three circles, bold
NAME_PX = 56  # category names
LINE_GAP = 1.45  # line height in text sizes
EM_WIDTH = 0.6  # average character width of the serif face, in text sizes

# Columns: each circle is a boolean column named after the category it shows
ITEM = "Item"  # role: item
CIRCLE_A = "Trend Report"  # role: circle_a
CIRCLE_B = "Wardrobe Staple"  # role: circle_b
CIRCLE_C = "Guilty Closet"  # role: circle_c

# Data: replace this block with your own table, for example df = pd.read_csv("items.csv")
membership = {
    "Shackets": "A",
    "Digital Fashion": "A",
    "Micro Bags": "A",
    "White Sneakers": "B",
    "Trench Coats": "B",
    "Good Denim": "B",
    "Fast Fashion": "C",
    "Matching Sets": "C",
    "Oversized Blazers": "AB",
    "Straight-Leg Jeans": "AB",
    "Cottagecore": "AC",
    "Tie-Dye": "AC",
    "Minimalist Sneakers": "BC",
    "Linen Separates": "BC",
    "Quiet Luxury": "ABC",
    "Ballet Flats": "ABC",
}
df = pd.DataFrame(
    {
        ITEM: list(membership),
        CIRCLE_A: ["A" in zone for zone in membership.values()],
        CIRCLE_B: ["B" in zone for zone in membership.values()],
        CIRCLE_C: ["C" in zone for zone in membership.values()],
    }
)

# Plot: circle geometry, equilateral triangle of centers with the apex up
circle_names = [CIRCLE_A, CIRCLE_B, CIRCLE_C]
reach = SPREAD * RADIUS / math.sqrt(3)
centers = np.array(
    [
        (-reach * math.sin(math.radians(60)), -reach * math.cos(math.radians(60))),
        (reach * math.sin(math.radians(60)), -reach * math.cos(math.radians(60))),
        (0.0, reach),
    ]
)


def circle_outline(center, n=120):
    angles = 2 * np.pi * np.arange(n + 1) / n
    return list(zip(center[0] + RADIUS * np.cos(angles), center[1] + RADIUS * np.sin(angles), strict=True))


# One row per item: the zone is the pattern of its three booleans
flags = df[circle_names].to_numpy(dtype=bool)
zones = {}
for row, flag in enumerate(map(tuple, flags)):
    zones.setdefault(flag, []).append(row)

# Label placement: for each zone find the spot where the whole stack of text boxes
# stays inside the zone and as far from every outline as possible
gx, gy = np.meshgrid(np.arange(-X_HALF + 0.2, X_HALF - 0.2, 0.01), np.arange(-Y_HALF + 0.3, Y_HALF - 0.3, 0.01))


def clearance(px, py, flag):
    """Signed distance to the nearest outline: positive inside the zone, negative outside it."""
    signed = [
        (RADIUS - np.hypot(px - c[0], py - c[1])) * (1 if inside else -1)
        for c, inside in zip(centers, flag, strict=True)
    ]
    return np.min(signed, axis=0)


item_points = []
for flag, rows in zones.items():
    focal = all(flag)
    px_size = FOCAL_PX if focal else ITEM_PX
    line = LINE_GAP * px_size / PX_PER_UNIT
    n = len(rows)
    score = np.full(gx.shape, np.inf)
    for k, row in enumerate(rows):
        half_w = EM_WIDTH * (1.15 if focal else 1.0) * px_size * len(df[ITEM].iloc[row]) / 2 / PX_PER_UNIT
        for dy in (-line * 0.4, line * 0.4):
            for dx in (-half_w, 0.0, half_w):
                score = np.minimum(score, clearance(gx + dx, gy + dy + ((n - 1) / 2 - k) * line, flag))
    best = np.unravel_index(np.argmax(score), score.shape)
    zx, zy = gx[best], gy[best]
    for k, row in enumerate(rows):
        cy_item = zy + ((n - 1) / 2 - k) * line
        # pygal draws a label at its point offset by (+size, +1.33 size) px, so shift the point back;
        # the 0.35 term moves the text baseline to the visual center
        point = (zx - ITEM_PX / PX_PER_UNIT, cy_item + (1.33 * ITEM_PX - 0.35 * px_size) / PX_PER_UNIT)
        item_points.append({"value": point, "label": df[ITEM].iloc[row], "focal": focal})

# Category names sit outside each circle on its outer side, away from the diagram's center
name_points = []
for i in range(len(circle_names)):
    above = centers[i][1] > 0
    cx_ = centers[i][0] * 1.25
    cy_ = centers[i][1] + (RADIUS + 0.17) * (1 if above else -1)
    name_points.append((cx_ - ITEM_PX / PX_PER_UNIT, cy_ + (1.33 * ITEM_PX - 0.35 * NAME_PX) / PX_PER_UNIT))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE[:3]) + (INK,) * 4,
    opacity="1",
    opacity_hover="1",
    stroke_width=5,
    stroke_opacity=".90",
    stroke_opacity_hover=".90",
    title_font_size=50,
    label_font_size=22,
    major_label_font_size=22,
    legend_font_size=22,
    value_font_size=ITEM_PX,
    value_label_font_size=ITEM_PX,
    title_font_family="serif",
    label_font_family="serif",
    major_label_font_family="serif",
    legend_font_family="serif",
    value_font_family="serif",
    value_label_font_family="serif",
    transition="0",
)

chart = pygal.XY(
    width=SIZE,
    height=SIZE,
    style=custom_style,
    title="Fashion Micro-Trends 2026 · venn-labeled-items · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_minor_x_labels=False,
    show_minor_y_labels=False,
    xrange=(-X_HALF, X_HALF),
    range=(-Y_HALF, Y_HALF),
    margin=MARGIN,
    spacing=0,
    show_dots=True,
    dots_size=0,
    print_labels=True,
    print_values=False,
    pretty_print=True,
)

# Three circle outlines (one series per circle); fills are added to the SVG below
for center in centers:
    chart.add("", circle_outline(center), stroke=True, fill=False, show_dots=False)

# Item names as text-only labels at the placed points
chart.add("Items", [{"value": p["value"], "label": p["label"]} for p in item_points], stroke=False, show_dots=True)

# Category names, restyled below
for name, point in zip(circle_names, name_points, strict=True):
    chart.add("", [{"value": point, "label": name.upper()}], stroke=False, show_dots=True)

svg = chart.render().decode("utf-8")


# pygal cannot fill a closed polyline, so the circle fills go into the SVG
def fill_circle_path(svg_text, serie_idx, color, opacity):
    pattern = re.compile(
        r'(<g class="series serie-' + str(serie_idx) + r' color-\d+">\s*<path[^>]*?)class="line reactive nofill"'
    )
    return pattern.sub(
        r'\1class="line reactive" style="fill:' + color + ";fill-opacity:" + str(opacity) + r';stroke-width:6"',
        svg_text,
        count=1,
    )


for idx in range(3):
    svg = fill_circle_path(svg, idx, IMPRINT_PALETTE[idx], 0.18)


def restyle_label(svg_text, label_text, color, font_size):
    """Bold italic colored style for a category name; the text is centered on its point."""
    pattern = re.compile(
        r"<text(\s+x=\"[^\"]*\"\s+y=\"[^\"]*\")\s+class=\"label\">" + re.escape(label_text) + r"</text>"
    )
    repl = (
        r'<text\1 class="label" style="font-size:'
        + str(font_size)
        + "px;font-style:italic;font-weight:bold;fill:"
        + color
        + '">'
        + label_text
        + "</text>"
    )
    return pattern.sub(repl, svg_text, count=1)


for idx, name in enumerate(circle_names):
    svg = restyle_label(svg, name.upper(), IMPRINT_PALETTE[idx], NAME_PX)

# Labels are centered on their point; pygal paints text on dark series colors white, so use INK instead
svg = re.sub(r"(\.text-overlay text\.label \{)", r"\1 text-anchor: middle;", svg)
svg = re.sub(r"(\.text-overlay \.color-\d+ text \{\s*fill:\s*)[^;}\s]+", r"\1" + INK, svg)

# Items in all three circles get bold emphasis
for item in (p["label"] for p in item_points if p["focal"]):
    svg = re.sub(
        r"(<text)(\s+x=\"[^\"]*\"\s+y=\"[^\"]*\"\s+class=\"label\">" + re.escape(item) + r"</text>)",
        r'\1 style="font-weight:bold;font-size:' + str(FOCAL_PX) + r'px"\2',
        svg,
    )

# Editorial subtitle at a fixed canvas position
subtitle = (
    f'<g class="anyplot-subtitle"><text x="{SIZE // 2}" y="{SIZE - 40}" '
    f'style="font-family:serif;font-style:italic;font-size:38px;fill:{INK_SOFT};text-anchor:middle">'
    "Sixteen micro-trends, three wardrobe moods, and the truth in the overlap"
    "</text></g>"
)
svg = svg.replace("</svg>", subtitle + "</svg>")

# Save: interactive HTML with the SVG inline, plus the PNG
with open(f"plot-{THEME}.html", "w") as f:
    f.write("<!doctype html><html><body style='margin:0;background:" + PAGE_BG + "'>" + svg + "</body></html>")

cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=SIZE, output_height=SIZE)
