""" anyplot.ai
scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
UNIT_RADIUS = 1.0  # the reference circle of the complex plane
ARROW_LENGTH = 0.28  # arrowhead barb length in data units (capped at 40% of a short vector)
ARROW_SPREAD = np.radians(24)  # angle between the shaft and each barb
VECTOR_DOTS = [20, 16, 22]  # dot radius in px of the tip marker, per category in order
VECTOR_STROKES = [  # stroke per category in order; a dashed stroke marks a computed result
    {"width": 6, "linecap": "round", "opacity": 0.9},
    {"width": 6, "linecap": "round", "opacity": 0.85},
    {"width": 6, "dasharray": "14, 7", "linecap": "round", "opacity": 0.95},
]
# Plot area of this layout in px (measured from the rendered SVG). The square canvas gives a plot
# area a little wider than tall, so the real axis reaches further to keep one unit equally long.
PLOT_W, PLOT_H = 2021.2, 1714.0
LABEL_FS = 36  # px, annotation text
CHAR_W = 0.65 * LABEL_FS  # glyph width of DejaVu Sans in px, a little generous so boxes are not narrower than the text

# Columns: set these to your table's column names
REAL = "Real Axis"  # role: real
IMAGINARY = "Imaginary Axis"  # role: imaginary
LABEL = "Annotation"  # role: label
CATEGORY = "Category"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("complex_numbers.csv")
roots = [np.exp(2j * np.pi * k / 3) for k in range(3)]
samples = [2.5 + 1.0j, -1.8 + 1.5j, 1.0 - 2.0j, -0.5 - 1.5j]
numbers = roots + samples + [samples[0] + samples[1]]  # the last one is the vector sum z1 + z2
names = [f"ω{k}" for k in range(len(roots))] + [f"z{k + 1}" for k in range(len(samples))] + ["z1+z2"]
categories = ["Roots of Unity (3rd)"] * len(roots) + ["Sample Points"] * len(samples) + ["z1+z2 (Vector Sum)"]
df = pd.DataFrame(
    {
        REAL: [z.real for z in numbers],
        IMAGINARY: [z.imag for z in numbers],
        LABEL: [f"{n}={z.real:.1f}{z.imag:+.1f}i" for n, z in zip(names, numbers, strict=True)],
        CATEGORY: categories,
    }
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[REAL, IMAGINARY]).fillna({LABEL: "", CATEGORY: "Other"})  # a vector needs both parts
extent = np.ceil(max(df[REAL].abs().max(), df[IMAGINARY].abs().max())) + 0.5
x_extent = extent * PLOT_W / PLOT_H  # same px per unit on both axes
tick_step = 10 ** np.floor(np.log10(extent / 3))  # about three ticks per side, on a round number
PYGAL_PAD = 1.04  # pygal widens each range by 4 %
ppu = PLOT_H / (2 * extent * PYGAL_PAD)  # px per data unit

title = "scatter-complex-plane · python · pygal · anyplot.ai"
title_fs = max(44, round(66 * 67 / max(len(title), 67)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    value_colors=[INK] * len(IMPRINT_PALETTE),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=title_fs,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=36,
    stroke_width=6,
    opacity=0.94,
    opacity_hover=1.0,
)

# Square canvas keeps the aspect ratio equal so the unit circle looks circular
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    x_title=REAL,
    y_title=IMAGINARY,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=24,
    stroke=False,
    dots_size=12,
    show_x_guides=True,
    show_y_guides=True,
    truncate_legend=-1,
    margin_bottom=140,
    margin_left=100,
    margin_right=80,
    margin_top=100,
    range=(-extent, extent),
    xrange=(-x_extent, x_extent),
    # whole-number ticks inside the range keep pygal from widening either range to a tick boundary
    x_labels=(tick_step * np.arange(-int(x_extent / tick_step), int(x_extent / tick_step) + 1)).tolist(),
    y_labels=(tick_step * np.arange(-int(extent / tick_step), int(extent / tick_step) + 1)).tolist(),
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
        "inline:.serie-3 .line { stroke-width: 2.5px !important; }",  # the unit circle stays a thin guide
        "inline:.text-overlay text.label { text-anchor: middle; }",  # centered on the computed box
        "inline:#activate-serie-5 { display: none; }",  # the label carrier is no legend entry
    ],
    spacing=40,
    print_values=False,
    print_labels=True,
)

# One vector series per category: origin -> arrow tip, two barbs forming the arrowhead, then the
# marker at the value. The arrowhead tip stops at the marker's edge so the whole head shows.
no_dot = {"r": 0}
marker_gaps = []  # marker radius in data units, per row
obstacles = [(0.0, 0.0)]  # points of marks that a label must keep clear of
obstacles += [(UNIT_RADIUS * np.cos(t), UNIT_RADIUS * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 400)]
for i, (category, rows) in enumerate(df.groupby(CATEGORY, sort=False)):
    points = []
    marker_gap = VECTOR_DOTS[i % len(VECTOR_DOTS)] / ppu
    for re, im in zip(rows[REAL], rows[IMAGINARY], strict=True):
        z = complex(re, im)
        direction = z / abs(z)
        end = z - direction * marker_gap  # arrowhead tip at the marker's edge
        head = min(ARROW_LENGTH, 0.4 * abs(end))
        barbs = [end - head * direction * np.exp(1j * sign * ARROW_SPREAD) for sign in (1, -1)]
        # pygal joins every point of a series into one path (None does not break it), so the
        # path retraces its own steps: origin, arrow tip, barb, arrow tip, barb, arrow tip, marker
        end_point = {"value": (end.real, end.imag), "label": "", "node": no_dot}
        points += [
            {"value": (0.0, 0.0), "label": "", "node": no_dot},
            end_point,
            {"value": (barbs[0].real, barbs[0].imag), "label": "", "node": no_dot},
            end_point,
            {"value": (barbs[1].real, barbs[1].imag), "label": "", "node": no_dot},
            end_point,
            {"value": (re, im), "label": ""},
        ]
        for a, b in [(0j, end), (end, barbs[0]), (end, barbs[1])]:
            obstacles += [(p.real, p.imag) for p in a + (b - a) * np.linspace(0, 1, 48)]
        ring = marker_gap + 0.07  # a label keeps this far from the marker's centre
        obstacles += [(re + ring * np.cos(t), im + ring * np.sin(t)) for t in np.linspace(0, 6.28, 32)]
        obstacles.append((re, im))
        marker_gaps.append(marker_gap)
    chart.add(
        category,
        points,
        formatter=lambda p: f"{p[0]:.2f}{p[1]:+.2f}i",  # the tooltip reads as a complex number
        stroke=True,
        show_dots=True,
        dots_size=VECTOR_DOTS[i % len(VECTOR_DOTS)],
        stroke_style=VECTOR_STROKES[i % len(VECTOR_STROKES)],
    )

# Unit circle: subtle dashed reference
angles = np.linspace(0, 2 * np.pi, 180)
chart.add(
    "Unit Circle",
    [(float(UNIT_RADIUS * np.cos(t)), float(UNIT_RADIUS * np.sin(t))) for t in angles],
    stroke=True,
    show_dots=False,
    fill=False,
    stroke_style={"width": 2.5, "dasharray": "6, 6", "opacity": 0.6},
)

# Origin: drawn above all vectors
chart.add("Origin", [{"value": (0.0, 0.0), "label": ""}], stroke=False, dots_size=20)

# Labels: each one sits outward from the origin beside its own point; where another mark is in the
# way it turns aside step by step. They ride on invisible dots of a carrier series (no legend entry).
obstacles = np.array(obstacles)
boxes = []  # (center x, center y, half width, half height) of the labels placed so far
label_points = []
for re, im, text, marker_gap in zip(df[REAL], df[IMAGINARY], df[LABEL], marker_gaps, strict=True):
    z = complex(re, im)
    half_w = len(text) * CHAR_W / 2 / ppu
    half_h = LABEL_FS * 0.55 / ppu
    turns = [0, 15, -15, 30, -30, 45, -45, 60, -60, 80, -80, 100, -100, 125, -125, 150, -150, 180]
    for extra, turn in [(e, t) for e in (0.0, 0.1, 0.2, 0.3, 0.45, 0.6) for t in turns]:
        direction = z / abs(z) * np.exp(1j * np.radians(turn))
        reach = min(half_w / max(abs(direction.real), 1e-9), half_h / max(abs(direction.imag), 1e-9))
        center = z + direction * (reach + marker_gap + 0.07 + extra)
        cx, cy = center.real, center.imag
        pad = 0.05
        clear = not (
            (np.abs(obstacles[:, 0] - cx) < half_w + pad) & (np.abs(obstacles[:, 1] - cy) < half_h + pad)
        ).any()
        clear &= not (abs(cx) < half_w + pad or abs(cy) < half_h + pad)  # the two axes
        clear &= all(abs(cx - bx) > half_w + bw or abs(cy - by) > half_h + bh for bx, by, bw, bh in boxes)
        clear &= abs(cx) + half_w < x_extent and abs(cy) + half_h < extent
        if clear:
            break
    boxes.append((cx, cy, half_w, half_h))
    label_points.append({"value": (cx, cy), "label": text, "node": no_dot})
chart.add("Labels", label_points, stroke=False, show_dots=True)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
