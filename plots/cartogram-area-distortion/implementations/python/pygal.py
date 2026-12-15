"""anyplot.ai
cartogram-area-distortion: Cartogram with Area Distortion by Data Value
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-15
"""

import os
import sys


# Remove the script's own directory from sys.path so that `import pygal` finds
# the installed package rather than this file (which shares the package name).
_here = os.path.abspath(os.path.dirname(os.path.abspath(__file__)))
sys.path[:] = [p for p in sys.path if p and os.path.abspath(p) != _here]
del _here

from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (categorical positions; this plot uses the sequential ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored circles on the page), low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
DENSITY_CLASSES = 5  # number of log-spaced density classes in the legend

# Columns: set these to your table's column names
REGION = "Country"  # role: region
CODE = "Code"  # role: label
POPULATION = "Population (millions, 2024 est.)"  # role: value
AREA = "Land area (thousand km²)"  # role: extra
LON = "Centroid longitude (°)"  # role: geometry
LAT = "Centroid latitude (°)"  # role: geometry

# Data: replace this block with your own table, for example df = pd.read_csv("regions.csv")
df = pd.DataFrame(
    [
        # country, code, population (M), land area (1000 km²), centroid lon, centroid lat
        ("India", "IN", 1441, 3287, 79.0, 22.0),
        ("China", "CN", 1425, 9597, 104.0, 35.0),
        ("Indonesia", "ID", 278, 1905, 113.0, -2.0),
        ("Pakistan", "PK", 240, 882, 69.0, 30.0),
        ("Bangladesh", "BD", 173, 148, 90.0, 24.0),
        ("Japan", "JP", 124, 378, 138.0, 36.0),
        ("Philippines", "PH", 117, 300, 122.0, 12.0),
        ("Vietnam", "VN", 99, 331, 106.0, 16.0),
        ("South Korea", "KR", 52, 100, 128.0, 36.5),
        ("Nigeria", "NG", 224, 924, 8.0, 9.0),
        ("Ethiopia", "ET", 126, 1104, 40.0, 8.0),
        ("Egypt", "EG", 113, 1001, 30.0, 27.0),
        ("DR Congo", "CD", 102, 2345, 23.0, -3.0),
        ("South Africa", "ZA", 60, 1221, 25.0, -29.0),
        ("Kenya", "KE", 55, 580, 38.0, 0.5),
        ("Russia", "RU", 144, 17098, 100.0, 61.0),
        ("Germany", "DE", 84, 357, 10.0, 51.0),
        ("United Kingdom", "GB", 68, 244, -2.0, 54.0),
        ("France", "FR", 68, 640, 2.0, 46.5),
        ("Italy", "IT", 59, 301, 12.5, 42.5),
        ("United States", "US", 340, 9834, -98.0, 39.0),
        ("Brazil", "BR", 216, 8516, -52.0, -10.0),
        ("Mexico", "MX", 130, 1964, -102.0, 23.0),
        ("Colombia", "CO", 52, 1139, -73.0, 4.0),
        ("Australia", "AU", 27, 7692, 134.0, -25.0),
    ],
    columns=[REGION, CODE, POPULATION, AREA, LON, LAT],
)

# Plot
density = df[POPULATION] / df[AREA] * 1000  # people per km²
share_ratio = (df[POPULATION] / df[POPULATION].sum()) / (df[AREA] / df[AREA].sum())  # >1: grows vs the map

# Axis window around the true centroids, in degrees; the layout below works in pixels
x_lo, x_hi = df[LON].min() - 20, df[LON].max() + 20
y_lo, y_hi = df[LAT].min() - 16, df[LAT].max() + 12
PLOT_W_PX = 2950
px_per_deg = PLOT_W_PX / (x_hi - x_lo)

# Dorling layout: circle area proportional to population, each circle pulled toward
# its true centroid and pushed off overlapping neighbours
MAX_RADIUS_PX = 150
radius = MAX_RADIUS_PX * np.sqrt(df[POPULATION] / df[POPULATION].max()).to_numpy()
home = np.column_stack([df[LON], df[LAT]]) * px_per_deg
pos = home.copy()
GAP_PX = 75  # room for a label between neighbouring circles
for _ in range(600):
    for i in range(len(pos)):
        for j in range(i + 1, len(pos)):
            d = pos[j] - pos[i]
            dist = float(np.hypot(*d)) or 1e-6
            overlap = radius[i] + radius[j] + GAP_PX - dist
            if overlap > 0:
                shift = d / dist * overlap / 2
                pos[i] -= shift
                pos[j] += shift
    pos += (home - pos) * 0.02
layout = pos / px_per_deg

# Density classes: log-spaced, one pygal series per class so the legend is the color key
edges = np.geomspace(density.min(), density.max(), DENSITY_CLASSES + 1)
edges[0] *= 0.999
edges[-1] *= 1.001
classes = np.clip(np.searchsorted(edges, density, side="right") - 1, 0, DENSITY_CLASSES - 1)


present = [k for k in range(DENSITY_CLASSES) if (classes == k).any()]
class_colors = [ramp_color(SEQ_MARKS, k / (DENSITY_CLASSES - 1)) for k in present]
series_colors = class_colors + [INK, INK_MUTED]

title = "World Population Cartogram · cartogram-area-distortion · python · pygal · anyplot.ai"
subtitle = (
    "Circle area = population (2024 est.) · Color = population density (people per km²)"
    "\nSmall grey dots mark each country's true location"
)
title_fontsize = max(44, round(66 * 67 / len(title)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(series_colors),
    opacity="1",
    opacity_hover="1",
    title_font_size=title_fontsize,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=40,
    value_font_size=44,
    value_label_font_size=44,
    value_colors=(INK,) * (len(class_colors) + 2),
    stroke_width=2.5,
    custom_css="text.value {text-anchor: middle !important}",
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=f"{title}\n{subtitle}",
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(x_lo, x_hi),
    range=(y_lo, y_hi),
    print_labels=False,
    print_values=True,
    legend_at_bottom=True,
    legend_box_size=34,
    dots_size=4,
    margin=40,
    truncate_legend=-1,
)

for k in present:
    members = np.flatnonzero(classes == k)
    chart.add(
        f"{edges[k]:,.0f}–{edges[k + 1]:,.0f} people/km²",
        [
            {
                "value": (float(layout[i, 0]), float(layout[i, 1])),
                "node": {"r": float(radius[i])},
                "label": (
                    f"{df[REGION].iloc[i]}: {df[POPULATION].iloc[i]:,.0f}M people · "
                    f"×{share_ratio.iloc[i]:.1f} vs map area · {density.iloc[i]:,.0f} people/km²"
                ),
                "formatter": lambda _: "",
            }
            for i in members
        ],
        stroke=False,
    )

# pygal anchors printed text at its left edge, so the code labels ride on their own point per
# country, shifted left to centre the text and placed just under the circle, on the page
LABEL_SHIFT_PX = 71  # pygal starts the text 45 px right of its point; half the 52 px text width on top
chart.add(
    "ISO country code (under each circle)",
    [
        {
            "value": (
                float((layout[i, 0] * px_per_deg - LABEL_SHIFT_PX) / px_per_deg),
                float((layout[i, 1] * px_per_deg - radius[i] - 4) / px_per_deg),
            ),
            "formatter": lambda _, i=i: df[CODE].iloc[i],
        }
        for i in range(len(df))
    ],
    stroke=False,
    dots_size=0.5,
)

# Reference: true centroid of each country
chart.add(
    "True location (small dot)",
    [{"value": (float(a), float(b)), "formatter": lambda _: ""} for a, b in home / px_per_deg],
    stroke=False,
    dots_size=9,
)

# Save PNG and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
