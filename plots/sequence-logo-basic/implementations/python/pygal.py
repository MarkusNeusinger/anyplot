"""anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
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

# Imprint palette: all eight positions, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic exception: the standard DNA color convention maps onto Imprint members
DNA_COLORS = {"A": "#009E73", "C": "#4467A3", "G": "#BD8233", "T": "#AE3030"}
MIN_LABEL_BITS = 0.08  # segments shorter than this stay unlabeled

# Columns: set these to your table's column names
POSITION = "Position"  # role: position
LETTER = "Letter"  # role: letter
FREQUENCY = "Relative frequency"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("motif.csv")
# TATA-box promoter element, 10 positions; positions 2-7 form the conserved TATAAA core
_frequencies = [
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
        for pos, freqs in enumerate(_frequencies, start=1)
        for letter, freq in freqs.items()
    ]
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=POSITION, columns=LETTER, values=FREQUENCY, sort=False)
letters = table.columns.tolist()
freq = table.to_numpy()

# Information content per position: log2(alphabet size) minus Shannon entropy
entropy = -np.nansum(freq * np.log2(freq), axis=1)
info_bits = np.maximum(0.0, np.log2(len(letters)) - entropy)

# Per-position order: rank 0 is the least frequent letter (bottom), the last rank the most frequent (top)
order = np.argsort(np.nan_to_num(freq, nan=-1.0), axis=1)
letter_colors = {
    letter: DNA_COLORS.get(letter, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, letter in enumerate(letters)
}

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=52,
    title_font_family="sans-serif",
    label_font_family="sans-serif",
    major_label_font_family="sans-serif",
    value_font_family="sans-serif",
    tooltip_font_size=36,
    tooltip_font_family="sans-serif",
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=style,
    title="sequence-logo-basic · python · pygal · anyplot.ai",
    x_title=POSITION,
    y_title="Information content (bits)",
    show_x_guides=False,
    show_y_guides=True,
    show_legend=False,
    print_values=True,
    print_values_position="center",
    rounded_bars=4,
    margin=80,
    margin_bottom=120,
    margin_top=100,
    spacing=6,
    y_labels_major_count=5,
    show_minor_y_labels=False,
    min_scale=0,
    range=(0, float(np.nanmax(info_bits)) * 1.1),
    x_label_rotation=0,
    tooltip_border_radius=10,
    tooltip_fancy_mode=True,
    js=[],
)
chart.x_labels = [str(p) for p in table.index]

# One series per rank, so each position stacks its own letters by frequency; each bar carries its letter's color
for rank in range(len(letters)):
    points = []
    for i, pos in enumerate(table.index):
        letter = letters[order[i, rank]]
        height = freq[i, order[i, rank]] * info_bits[i]
        if np.isnan(height):
            points.append(None)
            continue
        points.append(
            {
                "value": float(height),
                "color": letter_colors[letter],
                "label": f"Position {pos}: {letter} = {freq[i, order[i, rank]]:.0%}, {info_bits[i]:.2f} bits",
                "formatter": lambda _, text=letter, show=height >= MIN_LABEL_BITS: text if show else "",
            }
        )
    chart.add(f"Rank {rank + 1}", points)

# Save
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
