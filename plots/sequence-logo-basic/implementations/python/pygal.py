""" anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-24
"""

import os
import sys


# Remove the script's directory from sys.path so `import pygal` finds the
# installed package rather than this file (which shares the package name).
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or os.getcwd()) != _this_dir]

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Standard DNA colors (semantic exception): A green, C blue, G ochre, T red
DNA_COLORS = {"A": "#009E73", "C": "#4467A3", "G": "#BD8233", "T": "#AE3030"}
LETTER_FILL = 0.84  # share of a position's unit column that a letter fills
# Approximate size of the plot area in canvas pixels; it sets the stroke widths that build the letters
PLOT_W_PX, PLOT_H_PX = 2860, 1320

# Columns: set these to your table's column names
POSITION = "Position"  # role: position
LETTER = "Letter"  # role: letter
FREQUENCY = "Frequency"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("motif.csv")
# TATA-box promoter element, 10-position DNA motif; positions 2-7 form the conserved TATAAA core
frequencies = [
    {"A": 0.28, "C": 0.22, "G": 0.22, "T": 0.28},
    {"A": 0.05, "C": 0.05, "G": 0.05, "T": 0.85},
    {"A": 0.96, "C": 0.01, "G": 0.02, "T": 0.01},
    {"A": 0.02, "C": 0.02, "G": 0.01, "T": 0.95},
    {"A": 0.80, "C": 0.05, "G": 0.10, "T": 0.05},
    {"A": 0.78, "C": 0.05, "G": 0.12, "T": 0.05},
    {"A": 0.75, "C": 0.05, "G": 0.15, "T": 0.05},
    {"A": 0.10, "C": 0.10, "G": 0.65, "T": 0.15},
    {"A": 0.25, "C": 0.30, "G": 0.20, "T": 0.25},
    {"A": 0.30, "C": 0.20, "G": 0.25, "T": 0.25},
]
df = pd.DataFrame(
    [
        {POSITION: pos, LETTER: letter, FREQUENCY: freq}
        for pos, freqs in enumerate(frequencies, start=1)
        for letter, freq in freqs.items()
    ]
)

# Plot
table = df.pivot_table(index=POSITION, columns=LETTER, values=FREQUENCY, sort=False)
letters = [str(letter) for letter in table.columns]
letter_colors = {
    letter: DNA_COLORS.get(letter, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, letter in enumerate(letters)
}

# Information content per position: maximum entropy minus Shannon entropy
entropy = -(table * np.log2(table.where(table > 0, 1.0))).sum(axis=1)
info_content = (np.log2(len(letters)) - entropy).clip(lower=0.0)

# Letter skeletons in a unit box: polylines that pygal draws as thick strokes
arc = np.radians(np.linspace(40, 320, 40))
c_curve = list(zip(0.5 + 0.5 * np.cos(arc), 0.5 + 0.5 * np.sin(arc), strict=True))
g_arc = np.radians(np.linspace(40, 360, 44))
g_curve = list(zip(0.5 + 0.5 * np.cos(g_arc), 0.5 + 0.5 * np.sin(g_arc), strict=True)) + [(0.55, 0.5)]
u_arc = np.radians(np.linspace(180, 360, 24))
skeletons = {
    "A": [(0, 0), (0.33, 1), (0.67, 1), (1, 0), (0.83, 0.35), (0.17, 0.35)],
    "C": c_curve,
    "G": g_curve,
    "T": [(0, 1), (1, 1), (0.5, 1), (0.5, 0)],
    "U": [(0, 1)] + list(zip(0.5 + 0.5 * np.cos(u_arc), 0.5 + 0.5 * np.sin(u_arc), strict=True)) + [(1, 1)],
}
box = [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)]  # letters without a skeleton of their own

# One series per stack segment: the letter's skeleton stretched to the segment, stroked as thick as its size allows
x_px = PLOT_W_PX / (len(table.index) + 0.2)
peak = max(float(info_content.max()), 1e-9)
decade = 10 ** np.floor(np.log10(peak / 3))
y_step = next(m * decade for m in (1, 2, 5, 10) if m * decade >= peak / 3)  # round step, at most ~4 ticks
y_top = y_step * np.ceil(peak / y_step)
y_px = PLOT_H_PX / y_top
segments = []
for x, (pos, row) in enumerate(table.iterrows(), start=1):
    base = 0.0
    for letter in sorted(letters, key=lambda name: (row[name], name)):
        bits = row[letter] * info_content[pos]
        if bits > 0:
            width_px = LETTER_FILL * x_px
            stroke_px = max(3.0, min(0.2 * bits * y_px, 0.19 * width_px))
            pad_x, pad_y = stroke_px / 2 / x_px, stroke_px / 2 / y_px
            span_x, span_y = LETTER_FILL - 2 * pad_x, bits - 2 * pad_y
            points = [
                (round(x - span_x / 2 + gx * span_x, 4), round(base + pad_y + gy * span_y, 4))
                for gx, gy in skeletons.get(letter.upper(), box)
            ]
            segments.append((f"Pos {pos}: {letter}", points, letter, stroke_px))
        base += bits

# Colors follow the segments, one per series; strokes are fully opaque
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(letter_colors[letter] for _, _, letter, _ in segments),
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=48,
    title_font_family="sans-serif",
    label_font_family="sans-serif",
    major_label_font_family="sans-serif",
    tooltip_font_size=36,
    tooltip_font_family="monospace",
)

title = "sequence-logo-basic · python · pygal · anyplot.ai"
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=POSITION,
    y_title="Information content (bits)",
    show_x_guides=False,
    show_y_guides=True,
    show_legend=False,
    show_dots=False,
    margin=80,
    margin_bottom=120,
    margin_top=100,
    range=(0, y_top),
    xrange=(0.5 - 0.1, len(table.index) + 0.5 + 0.1),
    x_label_rotation=0,
    js=[],
)

chart.x_labels = list(range(1, len(table.index) + 1))
chart.y_labels = [round(float(tick), 6) for tick in np.arange(0, y_top + y_step / 2, y_step)]

# pygal's own rule for the line class beats a per-series stroke width, so each series gets its width by selector
stroke_css = "".join(
    f".serie-{i} .line{{stroke-width:{stroke_px:.2f}px !important;stroke-opacity:1 !important;stroke-linecap:square;stroke-linejoin:miter}}"
    for i, (_, _, _, stroke_px) in enumerate(segments)
)
chart.config.css = ["file://style.css", "file://graph.css", f"inline:{stroke_css}"]

for name, points, _, _ in segments:
    chart.add(name, points)

# Save PNG and HTML
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
