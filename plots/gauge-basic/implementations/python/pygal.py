""" anyplot.ai
gauge-basic: Basic Gauge Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import math
import os
import re
import sys
from pathlib import Path


# Remove script directory from path to avoid name collision with the pygal package
_script_dir = str(Path(__file__).parent)
sys.path = [p for p in sys.path if p != _script_dir]

import cairosvg  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
TRACK = "#DAD7CC" if THEME == "light" else "#3A3935"  # neutral half ring the value arc fills

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Zone rim, low to high: bad → warn → good (Imprint traffic-light anchors), blended for more or fewer zones
RIM_STOPS = ["#AE3030", "#DDCC77", "#009E73"]

# Columns: set these to your table's column names
VALUE = "Donation goal reached (%)"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = ["Threshold 1", "Threshold 2"]  # role: threshold_

# Data: replace this block with your own table, for example df = pd.read_csv("fundraiser.csv")
# Invented progress of a fundraising campaign toward its donation goal
df = pd.DataFrame({VALUE: [64], MIN_VALUE: [0], MAX_VALUE: [100]})

# Plot: reads only df and the constants above
value = float(df[VALUE].iloc[0])
min_value = float(df[MIN_VALUE].iloc[0])
max_value = float(df[MAX_VALUE].iloc[0])
thresholds = sorted(float(t) for t in df.reindex(columns=THRESHOLDS).iloc[0].dropna())
measure, _, unit = VALUE.partition(" (")
unit = unit.rstrip(")")
span = max_value - min_value


def fmt(x):
    return f"{x:g}{unit}"


# Landscape canvas. SolidGauge sizes its half ring by the shorter side of its plot area, so the chart is laid out
# on a taller page and the picture is cropped to the landscape canvas around the ring below.
WIDTH, HEIGHT, PAGE_HEIGHT = 3200, 1800, 2900
LABEL_FS = 80
_title = f"{measure.split(' reached')[0].title()} · gauge-basic · python · pygal · anyplot.ai"
_title_fs = max(36, min(72, round(2900 / (0.62 * len(_title)))))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    value_background=TRACK,
    colors=(IMPRINT_PALETTE[0],),
    title_font_size=_title_fs,
    value_font_size=LABEL_FS,
    tooltip_font_size=LABEL_FS * 2 / 3,  # the tooltip's value is drawn at 1.5 times this: as large as the end labels
    opacity="1",
    opacity_hover="1",
)

# The value goes in through chart.add: pygal draws the value arc on the half ring, clockwise from the left end
chart = pygal.SolidGauge(
    width=WIDTH,
    height=PAGE_HEIGHT,
    title=_title,
    style=custom_style,
    show_legend=False,
    half_pie=True,
    inner_radius=0.6,
)
shown = min(max(value, min_value), max_value) - min_value  # a value beyond an end stops the arc there
chart.add(measure, [{"value": shown, "max_value": span, "formatter": lambda _: fmt(value)}])

svg_str = chart.render().decode("utf-8")

# Ring geometry as pygal laid it out, in the coordinates of the plot group
_x0, CY, R = map(float, re.search(r'class="plot"><rect.*?<path d="M([\d.]+) ([\d.]+) A([\d.]+)', svg_str).groups())
CX = _x0 + R
_dx, _dy = map(float, re.search(r'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot">', svg_str).groups())


def ring_point(radius, v):
    """Position at a radius for a scale value on the half ring: left end at the minimum, clockwise to the right."""
    angle = math.pi * (1 - (v - min_value) / span)
    return CX + radius * math.cos(angle), CY - radius * math.sin(angle)


def blend(c0, c1, share):
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Thin zone rim just outside the ring, red to green, with each limit numbered; only a table with thresholds has one
extras = ""
edges = [min_value, *thresholds, max_value]
if thresholds:
    for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:], strict=True)):
        t = 2 * i / (len(edges) - 2)
        color = blend(RIM_STOPS[min(int(t), 1)], RIM_STOPS[min(int(t), 1) + 1], t - min(int(t), 1))
        ox0, oy0 = ring_point(1.06 * R, lo)
        ox1, oy1 = ring_point(1.06 * R, hi)
        ix1, iy1 = ring_point(1.02 * R, hi)
        ix0, iy0 = ring_point(1.02 * R, lo)
        large = int(hi - lo > span / 2)
        extras += (
            f'<path d="M {ox0:.1f} {oy0:.1f} A {1.06 * R:.1f} {1.06 * R:.1f} 0 {large} 1 {ox1:.1f} {oy1:.1f} '
            f'L {ix1:.1f} {iy1:.1f} A {1.02 * R:.1f} {1.02 * R:.1f} 0 {large} 0 {ix0:.1f} {iy0:.1f} Z" '
            f'fill="{color}" stroke="{PAGE_BG}" stroke-width="4"/>'
        )
    for limit in thresholds:
        lx, ly = ring_point(1.10 * R, limit)
        extras += (
            f'<text x="{lx:.1f}" y="{ly + 0.3 * LABEL_FS:.1f}" text-anchor="middle" font-size="{LABEL_FS * 0.8:.0f}"'
            f' fill="{INK}" font-family="sans-serif">{fmt(limit)}</text>'
        )

# Measure name inside the ring, under the value
extras += (
    f'<text x="{CX:.1f}" y="{CY - 0.05 * R:.1f}" text-anchor="middle" font-size="{0.095 * R:.0f}"'
    f' fill="{INK_SOFT}" font-family="sans-serif">{measure}</text>'
)
svg_str = svg_str.replace('<g class="gauge">', extras + '<g class="gauge">', 1)

# End labels carry the unit and the true limits; drawn after the arc so the value arc never covers them
svg_str = re.sub(r'<text [^>]*class="y-[01] bound reactive">[^<]*</text>', "", svg_str)
end_labels = "".join(
    f'<text x="{ring_point(0.8 * R, v)[0]:.1f}" y="{CY - 0.35 * LABEL_FS:.1f}" text-anchor="middle"'
    f' font-size="{LABEL_FS}" fill="{INK}" font-family="sans-serif">{fmt(v)}</text>'
    for v in (min_value, max_value)
)
svg_str = svg_str.replace('</g></g></g><g class="titles">', "</g></g>" + end_labels + '</g><g class="titles">', 1)
# The value stands large inside the ring
svg_str = re.sub(
    r'<text text-anchor="middle" x="([\d.]+)" y="[\d.]+" class="value gauge-sum">[^<]*<',
    rf'<text text-anchor="middle" x="\1" y="{CY - 0.2 * R:.1f}" class="value gauge-sum"'
    rf' style="fill:{INK};font-size:{0.34 * R:.0f}px;font-weight:bold">{fmt(value)}<',
    svg_str,
)

# Crop the tall page to the landscape canvas: title on top, ring below it, end labels at the bottom
CROP_TOP = _dy + CY - R - 0.20 * HEIGHT
svg_str = re.sub(r'viewBox="[^"]*"', f'viewBox="0 {CROP_TOP:.1f} {WIDTH} {HEIGHT}"', svg_str, count=1)
svg_str = re.sub(
    r'(<text x="[\d.]+" y=)"[\d.]+"( class="title plot_title")', rf'\1"{CROP_TOP + 1.4 * _title_fs:.1f}"\2', svg_str
)

cairosvg.svg2png(
    bytestring=svg_str.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=WIDTH, output_height=HEIGHT
)

# HTML: the SVG keeps pygal's JS tooltips
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg_str)
