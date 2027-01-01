"""anyplot.ai
radar-basic: Basic Radar Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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
COMPETENCY = "Competency"  # role: category
EMPLOYEES = ["Harbor Roast", "Ridge Blend", "Meadow Light"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("reviews.csv")
# Mean score (0-100) that a tasting panel gave three invented coffee blends;
# each blend has its own strengths and weaknesses.
df = pd.DataFrame(
    {
        COMPETENCY: ["Aroma", "Sweetness", "Acidity", "Body", "Low Bitterness", "Aftertaste"],
        EMPLOYEES[0]: [88, 35, 28, 92, 30, 75],
        EMPLOYEES[1]: [62, 80, 45, 55, 78, 40],
        EMPLOYEES[2]: [72, 58, 90, 22, 85, 68],
    }
)

# Plot: reads only df and the constants above
table = df.set_index(COMPETENCY)[EMPLOYEES]
title = "Mean Tasting Score (0–100) · radar-basic · python · pygal · anyplot.ai"

# Style — native-pixel font sizes targeting ~67 source-px title height at the
# canonical 2400x2400 square canvas (see default-style-guide.md "Proportional
# Sizing"); title is well under the 67-char baseline so no length scaling needed.
# Radial gridlines get a two-tier treatment (faint dotted minor rings, slightly
# firmer dashed major rings every 2nd label) instead of pygal's flat default —
# a subtler ring rhythm beyond the mandated style-guide baseline.
custom_style = Style(
    font_family='"Liberation Sans", "DejaVu Sans", Arial, sans-serif',
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=52,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    opacity=0.12,
    opacity_hover=0.55,
    stroke_opacity=1,
    guide_stroke_color=INK_FAINT,
    guide_stroke_dasharray="2,6",
    major_guide_stroke_color=INK_MUTED,
    major_guide_stroke_dasharray="9,4",
)

# Plot
chart = pygal.Radar(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=1,
    fill=True,
    dots_size=7,
    stroke_style={"width": 7, "linecap": "round", "linejoin": "round"},
    show_y_guides=True,
    y_labels_major_every=2,
    range=(0, 100),
    margin=30,
    margin_top=60,
    spacing=16,
    legend_box_size=44,
    # pygal's default stylesheets plus two rules: outlines keep their width (pygal's .reactive rule resets it to 1); only the data answers the pointer,
    # not the axis labels (which would show their raw position).
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis { pointer-events: none; } .series path.reactive { stroke-width: 7px !important; }",
    ],
)

chart.x_labels = table.index.tolist()
for label in table.columns:
    chart.add(label, table[label].tolist())

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
