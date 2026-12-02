"""anyplot.ai
scatter-basic: Basic Scatter Plot
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os
import sys


# Script filename shadows the installed `pygal` package when run as `python pygal.py`;
# dropping the script directory from sys.path lets the real package resolve.
sys.path.pop(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order; a single series takes the first entry (brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
STUDY_HOURS = "Study Hours per Week (hrs)"  # role: x
EXAM_SCORE = "Exam Score (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
n = 180
hours = np.random.uniform(1.5, 13.5, n)
scores = np.clip(hours * 4.8 + np.random.normal(0, 6.5, n) + 26, 20, 100)
df = pd.DataFrame({STUDY_HOURS: hours, EXAM_SCORE: scores})

# Plot
x_pad = (df[STUDY_HOURS].max() - df[STUDY_HOURS].min()) * 0.05
y_pad = (df[EXAM_SCORE].max() - df[EXAM_SCORE].min()) * 0.05
points = list(zip(df[STUDY_HOURS].tolist(), df[EXAM_SCORE].tolist(), strict=True))

font = "DejaVu Sans, Helvetica, Arial, sans-serif"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    font_family=font,
    title_font_family=font,
    label_font_family=font,
    major_label_font_family=font,
    legend_font_family=font,
    tooltip_font_family=font,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    tooltip_font_size=36,
    value_font_size=36,
    opacity=0.7,
    opacity_hover=0.95,
    stroke_opacity=1,
    stroke_opacity_hover=1,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="scatter-basic · python · pygal · anyplot.ai",
    x_title=STUDY_HOURS,
    y_title=EXAM_SCORE,
    stroke=False,
    dots_size=9,
    show_legend=False,
    show_x_guides=True,
    show_y_guides=True,
    x_value_formatter=lambda v: f"{v:.0f}",
    value_formatter=lambda v: f"{v:.0f}",
    range=(df[EXAM_SCORE].min() - y_pad, df[EXAM_SCORE].max() + y_pad),
    xrange=(df[STUDY_HOURS].min() - x_pad, df[STUDY_HOURS].max() + x_pad),
    x_labels_major_count=7,
    y_labels_major_count=9,
    margin=60,
    print_values=False,
    js=[],
)

chart.add("Exam score", points)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
