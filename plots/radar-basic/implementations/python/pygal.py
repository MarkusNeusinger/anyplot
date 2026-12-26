"""anyplot.ai
radar-basic: Basic Radar Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import importlib
import os
import sys

import pandas as pd


# Prevent this file (pygal.py) from shadowing the installed pygal package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

pygal = importlib.import_module("pygal")
Style = importlib.import_module("pygal.style").Style

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
INK_FAINT = "rgba(107, 106, 99, 0.35)" if THEME == "light" else "rgba(168, 167, 159, 0.35)"

IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
ATTRIBUTE = "Aroma"  # role: category
SERIES = ["Calder"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("panel.csv")
# Mean aroma intensity (0 to 10) that a tasting panel gave an invented hop.
df = pd.DataFrame(
    {
        ATTRIBUTE: ["Citrus", "Tropical", "Berry", "Sweet", "Floral", "Herbal", "Spicy", "Resin"],
        SERIES[0]: [9.0, 7.0, 3.5, 5.0, 4.0, 2.5, 3.0, 6.5],
    }
)

# Plot: reads only df and the constants above
table = df.set_index(ATTRIBUTE)[SERIES]
title = "radar-basic · python · pygal · anyplot.ai\nAroma of the hop Calder, mean intensity from 0 to 10"
SCALE_MAX = 10
RINGS = [2, 4, 6, 8, 10]

# Style — native-pixel font sizes targeting ~67 source-px title height at the
# canonical 2400x2400 square canvas (see default-style-guide.md "Proportional
# Sizing"); title is well under the 67-char baseline so no length scaling needed.
custom_style = Style(
    font_family='"Liberation Sans", "DejaVu Sans", Arial, sans-serif',
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=56,
    stroke_width=9,
    opacity=0.18,
    opacity_hover=0.55,
    stroke_opacity=1,
    guide_stroke_color=INK_FAINT,
    major_guide_stroke_color=INK_FAINT,
)

# Plot
chart = pygal.Radar(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    show_legend=False,
    fill=True,
    dots_size=11,
    stroke_style={"width": 9, "linecap": "round", "linejoin": "round"},
    show_y_guides=True,
    range=(0, SCALE_MAX),
    y_labels=RINGS,
    margin=30,
    margin_top=60,
    spacing=16,
)

chart.x_labels = table.index.tolist()
for label in table.columns:
    chart.add(label, table[label].tolist())

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
