"""anyplot.ai
cartogram-area-distortion: Cartogram with Area Distortion by Data Value
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import math
import os
import sys
from itertools import pairwise


# Remove the script's own directory from sys.path so that `import pygal` finds
# the installed package rather than this file (which shares the package name).
_here = os.path.abspath(os.path.dirname(os.path.abspath(__file__)))
sys.path[:] = [p for p in sys.path if p and os.path.abspath(p) != _here]
del _here

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for colored marks, low -> high, with its own stops per theme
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


def contrast_ink(fill):
    """Page ink or its opposite, whichever reads better on the #RRGGBB fill (WCAG contrast)."""
    lin = [
        v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        for v in (int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5))
    ]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return "#1A1A17" if (lum + 0.05) / 0.05 > 1.05 / (lum + 0.05) else "#FAF8F1"


def dorling(anchors, radii, gap, box):
    """Circle centres: pulled to their anchors, pushed apart until none overlaps, kept inside box."""
    pos = anchors.copy()
    x0, y0, x1, y1 = box
    for step in range(700):
        pull = 0.04 if step < 650 else 0.0
        pos += (anchors - pos) * pull
        for i in range(len(pos)):
            for j in range(i + 1, len(pos)):
                delta = pos[j] - pos[i]
                dist = max(float(np.hypot(*delta)), 1e-6)
                overlap = radii[i] + radii[j] + gap - dist
                if overlap > 0:
                    shift = delta / dist * overlap / 2
                    pos[i] -= shift
                    pos[j] += shift
        pos[:, 0] = np.clip(pos[:, 0], x0 + radii, x1 - radii)
        pos[:, 1] = np.clip(pos[:, 1], y0 + radii, y1 - radii)
    return pos


# Constants
LABEL_FONT = 40  # px, country codes and key labels
SIZE_KEY = (50, 150, 500)  # reference populations (millions) for the size key
DENSITY_TICKS = (10, 30, 100, 300, 1000)  # people per km² labelled on the colour key
MAX_RADIUS = 260  # px, radius of the most populous country
PLOT_W, PLOT_H = 3140, 1614  # px, drawing area of the chart below the title

# Columns: set these to your table's column names
COUNTRY = "Country"  # role: region
CODE = "Code"  # role: label
POPULATION = "Population (million, 2024 est.)"  # role: value
AREA = "Land area (thousand km²)"  # role: area
LON = "Longitude (°)"  # role: geometry
LAT = "Latitude (°)"  # role: geometry

# Data: replace this block with your own table, for example df = pd.read_csv("countries.csv")
# Country centroids (lon, lat), 2024 population estimates and land areas
countries = [
    ("India", "IN", 1441, 3287, 79, 22),
    ("China", "CN", 1425, 9597, 104, 35),
    ("Indonesia", "ID", 278, 1905, 115, -3),
    ("Pakistan", "PK", 240, 882, 69, 30),
    ("Bangladesh", "BD", 173, 148, 90, 24),
    ("Japan", "JP", 124, 378, 138, 36),
    ("Philippines", "PH", 117, 300, 122, 12),
    ("Vietnam", "VN", 99, 331, 106, 16),
    ("South Korea", "KR", 52, 100, 128, 36.5),
    ("Nigeria", "NG", 224, 924, 8, 9),
    ("Ethiopia", "ET", 126, 1104, 40, 9),
    ("Egypt", "EG", 113, 1001, 30, 27),
    ("DR Congo", "CD", 102, 2345, 24, -3),
    ("South Africa", "ZA", 60, 1221, 25, -29),
    ("Kenya", "KE", 55, 580, 38, 0),
    ("Russia", "RU", 144, 17098, 90, 60),
    ("Germany", "DE", 84, 357, 10, 51),
    ("United Kingdom", "GB", 68, 244, -2, 54),
    ("France", "FR", 68, 640, 2, 46.5),
    ("Italy", "IT", 59, 301, 12.5, 42),
    ("United States", "US", 340, 9834, -98, 39),
    ("Brazil", "BR", 216, 8516, -52, -10),
    ("Mexico", "MX", 130, 1964, -102, 23),
    ("Colombia", "CO", 52, 1139, -73, 4),
    ("Australia", "AU", 27, 7692, 134, -25),
]
df = pd.DataFrame(countries, columns=[COUNTRY, CODE, POPULATION, AREA, LON, LAT])

# Plot: everything below derives from df
density = df[POPULATION] * 1000 / df[AREA]  # people per km²
log_density = np.log10(density)
ramp_t = (log_density - log_density.min()) / (log_density.max() - log_density.min())
fills = [ramp_color(SEQ_MARKS, t) for t in ramp_t]


def key_t(value):
    """Ramp position of a density value, on the same log scale as the circles."""
    return (math.log10(value) - log_density.min()) / (log_density.max() - log_density.min())


# Geographic anchors of the circles: true longitude and latitude, scaled to a drawing box
geo = np.column_stack([df[LON], df[LAT]]).astype(float)
geo = (geo - geo.min(axis=0)) / (geo.max(axis=0) - geo.min(axis=0))

# Main map: radius ∝ √population; bottom band of the drawing area is left to inset and keys
BAND = 0.23 * PLOT_H
k_pop = MAX_RADIUS / math.sqrt(df[POPULATION].max())
r_pop = k_pop * np.sqrt(df[POPULATION].to_numpy(dtype=float))
map_box = (0, BAND, PLOT_W, PLOT_H)
pad = MAX_RADIUS * 0.8
main_anchor = np.column_stack(
    [pad + geo[:, 0] * (PLOT_W - 2 * pad), BAND + pad + geo[:, 1] * (PLOT_H - BAND - 2 * pad)]
)
main_xy = dorling(main_anchor, r_pop, 16, map_box)

# Inset: the same anchors, circles sized by true land area
INSET_W, INSET_H = 0.3 * PLOT_W, BAND - 40
inset_x0, inset_y0 = 0.012 * PLOT_W, 0.012 * PLOT_H
r_area = (0.2 * INSET_H) * np.sqrt(df[AREA].to_numpy(dtype=float) / df[AREA].max())
INSET_PAD = 24  # px kept between the inset circles and its frame
inset_box = (inset_x0 + INSET_PAD, inset_y0 + INSET_PAD, inset_x0 + INSET_W - INSET_PAD, inset_y0 + INSET_H - 70)
inset_anchor = np.column_stack(
    [inset_x0 + geo[:, 0] * INSET_W, inset_y0 + (INSET_H - 70) * 0.05 + geo[:, 1] * (INSET_H - 70) * 0.9]
)
inset_xy = dorling(inset_anchor, r_area, 2, inset_box)

title = "World Population Cartogram · cartogram-area-distortion · python · pygal · anyplot.ai"
subtitle = "Circle area = population (2024 est.) · color = population density, people per km²"
title_fontsize = max(44, round(66 * 67 / len(title)))

# Series: one per country, then the land-area inset, its frame and the keys
series = []  # (title, points, fill, ink, css offset (dx, dy) of the label or None)
for i, row in df.iterrows():
    point = {
        "value": tuple(main_xy[i]),
        "node": {"r": float(r_pop[i])},
        "style": f"fill: {fills[i]}; stroke: {PAGE_BG}; stroke-width: 4",
        "label": row[CODE],
        "formatter": lambda _p, n=row[COUNTRY], m=row[POPULATION], d=density[i]: (
            f"{n}: {m:,.0f} million people, {d:,.0f} people per km²"
        ),
    }
    series.append((row[COUNTRY], [point], fills[i], contrast_ink(fills[i]), (0, 0)))

inset_points = [
    {
        "value": tuple(inset_xy[i]),
        "node": {"r": float(r_area[i])},
        "style": f"fill: {fills[i]}; stroke: {PAGE_BG}; stroke-width: 2",
        "formatter": lambda _p, n=df[COUNTRY][i], a=df[AREA][i]: f"{n}: {a * 1000:,.0f} km² of land",
    }
    for i in range(len(df))
]
series.append(("Land area", inset_points, INK_MUTED, INK, None))

# Inset title as a label at the frame's top left
inset_title = {"value": (inset_x0 + 20, inset_y0 + INSET_H - 35), "node": {"r": 0.1}, "label": "Land area"}
series.append(("Land area title", [inset_title], INK, INK, (0, 0, "start")))

# Size key: reference circles at the scale of the main map
key_base = 75  # px above the bottom edge: the circles stand on a common baseline
key_right = PLOT_W - 40
radii_ref = [k_pop * math.sqrt(ref) for ref in SIZE_KEY]
key_x = key_right - sum(2 * r for r in radii_ref) - 70 * (len(SIZE_KEY) - 1)
size_points, size_labels = [], []
for ref, r_ref in zip(SIZE_KEY, radii_ref, strict=True):
    key_x += r_ref
    size_points.append(
        {
            "value": (key_x, key_base + r_ref),
            "node": {"r": r_ref},
            "style": f"fill: none; stroke: {INK_MUTED}; stroke-width: 4",
            "formatter": lambda _p, m=ref: f"Size key: {m:,}M people",
        }
    )
    size_labels.append({"value": (key_x, key_base - 40), "node": {"r": 0.1}, "label": f"{ref:,}M"})
    key_x += r_ref + 70
series.append(("Population key", size_points, INK_MUTED, INK, None))
series.append(("Population key labels", size_labels, INK, INK, (0, 0)))
size_title = {
    "value": (key_right - 290, key_base + 2 * radii_ref[-1] + 45),
    "node": {"r": 0.1},
    "label": "People (millions)",
}
series.append(("Population key title", [size_title], INK, INK, (0, 0)))

# Colour key: a gradient of dots with tick labels under it
bar_x0, bar_x1 = PLOT_W * 0.37, PLOT_W * 0.37 + 700
bar_y = 190
grad = np.linspace(0, 1, 48)
grad_points = [
    {"value": (bar_x0 + g * (bar_x1 - bar_x0), bar_y), "node": {"r": 20}, "style": f"fill: {ramp_color(SEQ_MARKS, g)}"}
    for g in grad
]
series.append(("Density key", grad_points, INK_MUTED, INK, None))
tick_points = [
    {"value": (bar_x0 + key_t(v) * (bar_x1 - bar_x0), bar_y - 50), "node": {"r": 0.1}, "label": f"{v:,}"}
    for v in DENSITY_TICKS
    if 0 <= key_t(v) <= 1
]
series.append(("Density ticks", tick_points, INK, INK, (0, 0)))
key_title = {"value": ((bar_x0 + bar_x1) / 2, bar_y + 85), "node": {"r": 0.1}, "label": "People per km² (log scale)"}
series.append(("Density key title", [key_title], INK, INK, (0, 0)))

# Frame of the inset
frame = [
    (inset_x0, inset_y0),
    (inset_x0 + INSET_W, inset_y0),
    (inset_x0 + INSET_W, inset_y0 + INSET_H),
    (inset_x0, inset_y0 + INSET_H),
    (inset_x0, inset_y0),
]

# Label placement: pygal writes a label right of and below its dot; these rules centre it
css = ["file://style.css", "file://graph.css"]
for n, (_, _, _, _, shift) in enumerate(series):
    if shift is not None:
        anchor = "middle" if len(shift) == 2 else shift[2]
        css.append(
            f"inline:.text-overlay .serie-{n} text {{ text-anchor: {anchor}; "
            f"transform: translate({-LABEL_FONT}px, {-LABEL_FONT + shift[1]}px); }}"
        )

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(s[2] for s in series) + (INK_MUTED,),
    value_colors=tuple(s[3] for s in series) + (INK_MUTED,),
    title_font_size=title_fontsize,
    label_font_size=LABEL_FONT,
    major_label_font_size=LABEL_FONT,
    legend_font_size=LABEL_FONT,
    value_font_size=LABEL_FONT,
    value_label_font_size=LABEL_FONT,
    tooltip_font_size=LABEL_FONT,
    opacity="1",
    dot_opacity="1",
    stroke_opacity="1",
    stroke_width=4,
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=f"{title}\n{subtitle}",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    print_labels=True,
    print_values=False,
    stroke=False,
    xrange=(0, PLOT_W),
    range=(0, PLOT_H),
    margin=30,
    css=css,
)
for name, points, _, _, _ in series:
    chart.add(name, points, stroke=False)
chart.add("Inset frame", frame, stroke=True, show_dots=False, stroke_style={"width": 3})

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
