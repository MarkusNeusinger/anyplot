"""anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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

# Columns: set these to your table's column names
POSITION = "Position"  # role: position
LETTER = "Letter"  # role: letter
FREQUENCY = "Frequency"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("motif.csv")
# TATA-box promoter element, 10-position DNA motif; positions 2-7 form the conserved TATAAA core
frequencies = [
    {"A": 0.28, "C": 0.22, "G": 0.22, "T": 0.28},
    {"A": 0.05, "C": 0.05, "G": 0.05, "T": 0.85},
    {"A": 0.85, "C": 0.05, "G": 0.05, "T": 0.05},
    {"A": 0.05, "C": 0.05, "G": 0.05, "T": 0.85},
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

# Evenly spaced round y ticks with headroom above the tallest stack
ic_top = max(float(info_content.max()), 1e-9) * 1.04
magnitude = 10 ** np.floor(np.log10(ic_top / 5))
y_step = float(next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= ic_top / 5))
y_max = float(np.ceil(ic_top / y_step) * y_step)
y_ticks = [round(i * y_step, 10) for i in range(int(round(y_max / y_step)) + 1)]


def arc(start_deg, end_deg, steps=24):
    """Points on the ellipse that fills the unit box, from start_deg to end_deg."""
    angles = np.radians(np.linspace(start_deg, end_deg, steps))
    return [(0.5 + 0.5 * np.cos(a), 0.5 + 0.5 * np.sin(a)) for a in angles]


# Capital letters as strokes in a unit box (width 0..1, height 0..1)
GLYPHS = {
    "A": [[(0, 0), (0.5, 1), (1, 0)], [(0.2, 0.38), (0.8, 0.38)]],
    "C": [arc(45, 315)],
    "G": [arc(45, 360) + [(0.55, 0.5)]],
    "T": [[(0, 1), (1, 1)], [(0.5, 1), (0.5, 0)]],
}
BOX = [[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]]  # fallback for a letter without a glyph

SLOT_WIDTH = 0.8  # letter width in position units
STROKE_PX = 14  # stroke width of the letters
PX_PER_BIT = 1350 / y_max  # approximate plot height in pixels per bit
PX_PER_POS = 2850 / len(table)  # approximate plot width in pixels per position
MIN_SEGMENT_BITS = 0.02  # a segment shorter than this draws no letter

# Every letter of every stack is its own glyph, stretched to the segment's width and
# height: the least frequent letter at the bottom, the most frequent on top.
strokes = []  # (letter, points) per stroke; pygal joins the points of one series
for pos, row in table.iterrows():
    bottom = 0.0
    for letter in sorted(letters, key=lambda letter: (row[letter], letter)):
        height = row[letter] * info_content[pos]
        top = bottom + height
        if height >= MIN_SEGMENT_BITS:
            # inset by half a stroke so the letters meet exactly at the segment edges
            dy = min(STROKE_PX / 2 / PX_PER_BIT, height / 4)
            dx = STROKE_PX / 2 / PX_PER_POS
            x0, x1 = pos - SLOT_WIDTH / 2 + dx, pos + SLOT_WIDTH / 2 - dx
            y0, y1 = bottom + dy, top - dy
            for stroke in GLYPHS.get(letter, BOX):
                strokes.append((letter, [(x0 + (x1 - x0) * u, y0 + (y1 - y0) * v) for u, v in stroke]))
        bottom = top

series_colors = tuple(letter_colors[letter] for letter, _ in strokes)
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=series_colors,
    opacity="1",
    stroke_width=STROKE_PX,
    opacity_hover="1",
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=48,
    title_font_family="sans-serif",
    label_font_family="sans-serif",
    major_label_font_family="sans-serif",
    legend_font_family="sans-serif",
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
    show_dots=False,
    stroke=True,
    margin=80,
    margin_bottom=120,
    margin_top=100,
    show_legend=False,  # the standard DNA colors name the letters themselves
    tooltip_border_radius=10,
    xrange=(0.5, len(table) + 0.5),
    range=(0, y_max),
    include_x_axis=True,
    x_label_rotation=0,
    js=[],
)

chart.x_labels = [float(pos) for pos in table.index]
chart.x_value_formatter = lambda x: f"{x:g}"
chart.y_labels = y_ticks
chart.value_formatter = lambda y: f"{y:g}"

for letter, points in strokes or [(letters[0], [(0.5, 0.0), (0.5, y_max)])]:
    chart.add(letter, points, stroke_style={"width": STROKE_PX, "linecap": "butt", "linejoin": "round"})

# Save PNG and HTML
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
