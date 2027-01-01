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
COMPETENCY = "Competency"  # role: category
EMPLOYEES = [
    "Employee A — Technical Expert",
    "Employee B — Team Leader",
    "Employee C — Creative Visionary",
]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("reviews.csv")
# Three employees with distinct competency profiles: technical expert,
# collaborative leader, and creative visionary, to highlight trade-offs.
df = pd.DataFrame(
    {
        COMPETENCY: ["Technical Skills", "Teamwork", "Problem Solving", "Leadership", "Creativity", "Communication"],
        EMPLOYEES[0]: [92, 78, 88, 72, 80, 85],
        EMPLOYEES[1]: [68, 92, 82, 88, 74, 80],
        EMPLOYEES[2]: [76, 70, 74, 85, 95, 72],
    }
)

# Plot: reads only df and the constants above
table = df.set_index(COMPETENCY)[EMPLOYEES]
title = "radar-basic · python · pygal · anyplot.ai"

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
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    opacity=0.22,
    opacity_hover=0.55,
    stroke_opacity=0.9,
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
    dots_size=5,
    stroke_style={"width": 3, "linecap": "round", "linejoin": "round", "dasharray": "14,6"},
    show_y_guides=True,
    y_labels_major_every=2,
    range=(0, 100),
    margin=30,
    margin_top=60,
    spacing=16,
    legend_box_size=44,
    # pygal's default stylesheets plus one rule: only the data answers the pointer,
    # not the axis labels (which would show their raw position).
    css=["file://style.css", "file://graph.css", "inline:.axis { pointer-events: none; }"],
)

chart.x_labels = table.index.tolist()
for label in table.columns:
    chart.add(label, table[label].tolist())

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
