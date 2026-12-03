"""anyplot.ai
count-basic: Basic Count Plot
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-08-11
"""

import os
import sys


# Work around naming conflict: this pygal.py file shadows the pygal package,
# so drop its own directory from the import path
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]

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
LIKERT = ["Very Dissatisfied", "Dissatisfied", "Neutral", "Satisfied", "Very Satisfied"]  # natural order of the scale

# Columns: set this to your table's column name
RESPONSE = "Satisfaction Level"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame(
    {
        RESPONSE: (
            ["Very Dissatisfied"] * 1
            + ["Dissatisfied"] * 5
            + ["Neutral"] * 8
            + ["Satisfied"] * 21
            + ["Very Satisfied"] * 15
        )
    }
)

# Plot: counts are derived from the raw observations
counts = df[RESPONSE].value_counts()
order = [c for c in LIKERT if c in counts.index] + [c for c in counts.index if c not in LIKERT]
counts = counts.reindex(order)
total = int(counts.sum())

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity="1",
    value_colors=(INK,),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    tooltip_font_size=32,
    stroke_width=2.5,
    # Solid, not dashed, y-guides per the style guide
    guide_stroke_dasharray="none",
    major_guide_stroke_dasharray="none",
)

chart = pygal.Bar(
    width=3200,
    height=1800,
    style=custom_style,
    title="count-basic · python · pygal · anyplot.ai",
    x_title=RESPONSE,
    y_title="Number of Responses",
    show_legend=False,
    show_y_guides=True,
    show_x_guides=False,
    print_values=True,
    print_values_position="top",
    value_formatter=lambda x: str(int(x)),
    rounded_bars=8,
    margin=50,
    spacing=60,
    truncate_label=-1,
    min_scale=2,
    range=(0, int(counts.max() * 1.1) + 1),
)
chart.x_labels = [str(c) for c in counts.index]

# One series, one color; the hover tooltip carries each category's share
chart.add("Responses", [{"value": int(n), "label": f"{n / total:.0%} of responses"} for n in counts])

# Save outputs
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
