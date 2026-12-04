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
MIN_LETTER_BITS = 0.05  # a stack segment shorter than this is too small to carry its letter
Y_TICKS = 4  # number of evenly spaced y intervals
GLYPH_HEIGHT_SHARE = 0.86  # share of a segment's height its letter fills
GLYPH_WIDTH_SHARE = 0.72  # share of a bar's width its letter fills
CAP_HEIGHT_EM = 0.72  # cap height of the sans-serif letter face, in em
MIN_SCALE = 0.05  # a letter squeezed below this share of its size stays off
ADVANCE_EM = 0.68  # advance width of a bold capital, in em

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

# Stack order per position: least frequent letter at the bottom, most frequent on top.
# pygal stacks series in a fixed order, so each series is one frequency rank
# and every bar carries the color and letter of the letter at that rank.
rank_series = [[] for _ in letters]
for pos, row in table.iterrows():
    ranked = sorted(letters, key=lambda letter: (row[letter], letter))
    for rank, letter in enumerate(ranked):
        rank_series[rank].append(
            {
                "value": round(row[letter] * info_content[pos], 4),
                "color": letter_colors[letter],
                "label": f"Pos {pos}: {letter} = {row[letter]:.0%}, IC={info_content[pos]:.2f} bits",
                "formatter": (lambda x, text=letter: text if x > MIN_LETTER_BITS else ""),
            }
        )

# Y-axis upper bound with headroom above the tallest stack
raw_step = max(info_content.max(), 1e-6) / Y_TICKS
y_step = round(raw_step, -int(np.floor(np.log10(raw_step))))
y_max = y_step * np.ceil(info_content.max() / y_step)
y_ticks = [round(float(i * y_step), 10) for i in range(int(round(y_max / y_step)) + 1)]
GLYPH_PX = 48  # font size the letters are drawn at before they are stretched


def stretch_glyphs(root):
    """Stretch every letter pygal prints to fill its bar segment: height from the segment, width from the bar."""

    def groups(css_class):
        return [g for g in root.iter("g") if g.get("class") == css_class]

    plot = groups("plot")[0]
    overlay = groups("plot text-overlay")[0]
    bars_by_serie = {g.get("class"): g for g in plot.findall("g")}
    for texts_g in overlay.findall("g"):
        rects = list(bars_by_serie[texts_g.get("class")].iter("rect"))
        for rect, text in zip(rects, texts_g.findall("text"), strict=True):
            if not text.text:
                continue
            x, y, w, h = (float(rect.get(k)) for k in ("x", "y", "width", "height"))
            scale_y = GLYPH_HEIGHT_SHARE * h / (CAP_HEIGHT_EM * GLYPH_PX)
            scale_x = GLYPH_WIDTH_SHARE * w / (ADVANCE_EM * GLYPH_PX)
            if scale_y < MIN_SCALE:
                continue
            baseline = y + h / 2 + CAP_HEIGHT_EM * GLYPH_PX * scale_y / 2
            text.set("x", "0")
            text.set("y", "0")
            text.set("transform", f"translate({x + w / 2:.2f},{baseline:.2f}) scale({scale_x:.3f},{scale_y:.3f})")
            text.set("style", "font-family:sans-serif;font-weight:bold;font-size:%dpx" % GLYPH_PX)
    return root


# The first series (frequency ranks) take their color per bar; the legend keys follow
series_colors = tuple(letter_colors[letter] for letter in letters) * 2
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=series_colors,
    value_colors=("#FAF8F1",) * len(series_colors),
    opacity=0.92,
    opacity_hover=1.0,
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=48,
    value_font_size=GLYPH_PX,
    title_font_family="sans-serif",
    label_font_family="sans-serif",
    major_label_font_family="sans-serif",
    legend_font_family="sans-serif",
    value_font_family="sans-serif",
    tooltip_font_size=36,
    tooltip_font_family="monospace",
)

title = "sequence-logo-basic · python · pygal · anyplot.ai"
chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=POSITION,
    y_title="Information content (bits)",
    show_x_guides=False,
    show_y_guides=True,
    margin=80,
    margin_bottom=120,
    margin_top=100,
    spacing=6,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(letters),
    legend_box_size=40,
    print_values=True,
    print_zeroes=False,
    print_values_position="center",
    rounded_bars=4,
    y_labels=y_ticks,
    truncate_legend=-1,
    tooltip_border_radius=10,
    tooltip_fancy_mode=True,
    min_scale=0,
    range=(0, y_max),
    x_label_rotation=0,
    js=[],
)

chart.add_xml_filter(stretch_glyphs)
chart.x_labels = [str(pos) for pos in table.index]

# Rank series carry the data; their titles are None so they stay out of the legend
for values in rank_series:
    chart.add(None, values)

# Legend keys: one empty series per letter, colored like its bars
for letter in letters:
    chart.add(letter, [])

# Save PNG and HTML
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
