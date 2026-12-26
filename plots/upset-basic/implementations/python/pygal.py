""" anyplot.ai
upset-basic: UpSet Plot for Multi-Set Intersection Analysis
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os
import re
from collections import Counter

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "#D9D6CA" if THEME == "light" else "#3A3A35"  # faint row bands and guides
EMPTY_DOT = "#CFCCBF" if THEME == "light" else "#46463F"  # non-member dots: present but muted

# Imprint palette: one color per intersection degree, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TOP_N = 10  # the number of largest intersections shown as columns

# Columns: set these to your table's column names
SUBSCRIBER = "Subscriber"  # role: element
ADDONS = ["Movies", "Series", "Live Sports", "Music", "Kids"]  # role: set_

# Data: replace this block with your own table, for example df = pd.read_csv("memberships.csv")
# One row per subscriber; one boolean column per add-on says whether the subscriber has it.
np.random.seed(42)
n_subscribers = 1500
addon_share = [0.42, 0.50, 0.20, 0.30, 0.17]
member = np.column_stack([np.random.rand(n_subscribers) < p for p in addon_share])
df = pd.DataFrame(member, columns=ADDONS)
df.insert(0, SUBSCRIBER, [f"S{i:04d}" for i in range(n_subscribers)])

# Plot: reads only df and the constants above
flags = df[ADDONS].fillna(False).astype(bool)  # a missing flag counts as not a member
members = flags[flags.any(axis=1)]  # subscribers in at least one set
combos = [frozenset(np.array(ADDONS)[row]) for row in members.to_numpy()]
top = Counter(combos).most_common(TOP_N)  # sorted by size, descending
set_size = flags.sum().sort_values(ascending=False)
sets = list(set_size.index)  # matrix rows, largest set first
n_sets, n_int = len(sets), len(top)
degrees = sorted({len(c) for c, _ in top})

W, H = 3200, 1800
# Target plot areas (x, y, width, height): the three charts share these edges, so bars, rows and columns line up
col_w = 160
BAR_BOX = (1180, 290, col_w * n_int, 620)  # intersection bars
MAT_BOX = (BAR_BOX[0], 990, BAR_BOX[2], 120 * n_sets)  # dot matrix
SET_BOX = (520, MAT_BOX[1], 560, MAT_BOX[3])  # set-size bars


# Hover box: filled with the page color, with a thin frame, so it reads on both themes
TOOLTIP_CSS = [
    "file://style.css",
    "file://graph.css",
    f"inline:.tooltip rect {{ fill: {PAGE_BG}; fill-opacity: 1; stroke: {EMPTY_DOT}; stroke-width: 3; }}",
    f"inline:.tooltip text {{ fill: {INK}; }}",
]


def style(colors, value_colors=(INK_SOFT,) * 8, stroke_width=2.5):
    """Shared chart chrome on a transparent background; each chart brings its own colors."""
    return Style(
        colors=colors,
        value_colors=value_colors,
        stroke_width=stroke_width,
        background="transparent",
        plot_background="transparent",
        foreground=INK_SOFT,
        foreground_strong=INK,
        foreground_subtle=GRID,
        guide_stroke_color=EMPTY_DOT,  # grid lines take the pale grey of the empty matrix dots
        major_guide_stroke_color=EMPTY_DOT,
        opacity="1",
        opacity_hover="1",
        title_font_size=60,
        label_font_size=44,
        major_label_font_size=44,
        legend_font_size=44,
        value_font_size=40,
        tooltip_font_size=48,
        font_family="Arial, Helvetica, sans-serif",
    )


def plot_rect(svg):
    """Return (x, y, w, h) of the plot area inside a rendered pygal SVG."""
    m = re.search(
        r'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot"><rect[^>]*width="([\d.]+)" height="([\d.]+)"', svg
    )
    return tuple(float(v) for v in m.groups())


# Intersection bars: one stacked series per degree gives the degree coloring and a native legend
bars = pygal.StackedBar(
    style=style(tuple(IMPRINT_PALETTE[d - 1] for d in degrees)),
    y_title="Subscribers",
    value_formatter=lambda v: str(int(v)) if v else "",
    show_x_labels=False,
    show_y_guides=True,
    show_x_guides=False,
    tooltip_fancy_mode=False,  # the box shows the intersection name and its count only
    css=TOOLTIP_CSS,
    print_values=True,
    print_values_position="top",
    legend_at_bottom=False,
    legend_box_size=36,
    range=(0, None),
    min_scale=4,
    spacing=30,
)
names = [" & ".join(s for s in sets if s in c) for c, _ in top]  # intersection names, largest set first
bars.x_labels = names
for d in degrees:
    bars.add(
        "1 add-on" if d == 1 else f"{d} add-ons",
        [{"value": n, "label": names[i]} if len(c) == d else None for i, (c, n) in enumerate(top)],
    )

# Set-size bars: horizontal bars, one row per set, named on the left; this chart carries the page title
set_bars = pygal.HorizontalBar(
    style=style((IMPRINT_PALETTE[0],), value_colors=(PAGE_BG,) * 8),
    title="Subscription Add-on Overlap · upset-basic · python · pygal · anyplot.ai",
    show_legend=False,
    css=TOOLTIP_CSS,
    y_title="Set size",
    y_labels=list(range(0, int(set_size.max()) + 1, 200)),
    show_y_guides=True,
    show_x_guides=False,
    print_values=True,
    range=(0, None),
    min_scale=3,
    spacing=30,
)
set_bars.x_labels = sets[::-1]  # pygal draws the first category at the bottom
set_bars.add("Set size", [int(set_size[s]) for s in sets[::-1]])

# Dot matrix: an XY chart, one connected line per intersection plus a muted series for the empty dots
matrix = pygal.XY(
    style=style((EMPTY_DOT, *[IMPRINT_PALETTE[len(c) - 1] for c, _ in top]), stroke_width=22),
    show_legend=False,
    tooltip_fancy_mode=False,
    css=TOOLTIP_CSS,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(0, n_int),
    range=(0, n_sets),
)


def dot(i, r):
    """A matrix dot whose hover box reads the column's intersection name and count."""
    return {"value": (i + 0.5, n_sets - r - 0.5), "label": names[i], "formatter": lambda _, n=top[i][1]: str(n)}


empty = [dot(i, r) for i, (c, _) in enumerate(top) for r, s in enumerate(sets) if s not in c]
matrix.add("Not in set", empty, stroke=False, dots_size=24)
for i, (c, _n) in enumerate(top):
    pts = [dot(i, r) for r in sorted(sets.index(s) for s in c)]
    matrix.add(str(i), pts, stroke_style={"width": 22, "linecap": "round"}, dots_size=40)

# Compose: each chart is rendered at the size that puts its plot area exactly on its box, then nested on the canvas.
# The titled chart is centered on the page and starts at the top; the others sit directly at their boxes.
layers = ""
for chart, (tx, ty, tw, th) in [(bars, BAR_BOX), (set_bars, SET_BOX), (matrix, MAT_BOX)]:
    titled = chart is set_bars
    chart.margin_left = chart.margin_top = chart.margin_right = chart.margin_bottom = 0
    chart.width, chart.height = 1000, 1000
    px, py, _, _ = plot_rect(chart.render(is_unicode=True))
    dx, dy = tx - px, 0 if titled else ty - py
    chart.width = round(2 * (W / 2 - dx)) if titled else round(px + tw)
    chart.margin_right = chart.width - round(px) - tw
    chart.margin_top = round(ty - py) if titled else 0
    for _ in range(6):  # height (and the titled chart's top margin) settle on a plot area exactly on its box
        svg = chart.render(is_unicode=True)
        _, cy, _, ph = plot_rect(svg)
        if abs(ph - th) < 1.5 and (not titled or abs(cy - ty) < 1.5):
            break
        chart.height += round(th - ph)
        if titled:
            chart.margin_top = max(chart.margin_top + round(ty - cy), 0)
            chart.height += round(ty - cy)
    svg = svg[svg.index("<svg") :]
    layers += svg.replace(
        "<svg ", f'<svg x="{dx:.1f}" y="{dy:.1f}" overflow="visible" width="{chart.width}" height="{chart.height}" ', 1
    )

svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
    f'width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="{PAGE_BG}"/>{layers}</svg>'
)

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>body{{margin:0;background:{PAGE_BG}}}</style></head><body>{svg}</body></html>"
    )
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=W, output_height=H)
