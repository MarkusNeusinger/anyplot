"""anyplot.ai
ecdf-basic: Basic ECDF Plot
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Created: 2026-06-25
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
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
DELIVERY_TIME = "Delivery time (minutes)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("deliveries.csv")
# 120 food-delivery times; gamma is right-skewed, realistic for order-to-door durations.
np.random.seed(42)
df = pd.DataFrame({DELIVERY_TIME: np.random.gamma(shape=6.0, scale=5.0, size=120)})

# Plot: reads only df and the constants above
sorted_values = np.sort(df[DELIVERY_TIME].dropna().to_numpy())
n = len(sorted_values)
ecdf_y = np.arange(1, n + 1) / n

# Step function: flat lead-in at 0, then a vertical jump of 1/n and a plateau at each observation
pad = (sorted_values[-1] - sorted_values[0]) * 0.03
step_points = [(float(sorted_values[0] - pad), 0.0), (float(sorted_values[0]), 0.0)]
for i in range(n):
    x_next = float(sorted_values[i + 1]) if i + 1 < n else float(sorted_values[-1] + pad)
    step_points.append((float(sorted_values[i]), float(ecdf_y[i])))
    step_points.append((x_next, float(ecdf_y[i])))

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
    tooltip_font_size=32,
    value_font_size=30,
    stroke_opacity=1,
    stroke_opacity_hover=1,
    opacity=1,
    opacity_hover=1,
    stroke_width=5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="ecdf-basic · python · pygal · anyplot.ai",
    x_title=DELIVERY_TIME,
    y_title="Cumulative proportion",
    show_dots=False,
    show_x_guides=True,
    show_y_guides=True,
    show_legend=False,
    range=(0, 1),
    x_labels_major_count=9,
    y_labels_major_count=6,
    value_formatter=lambda v: f"{v:.2f}",
    x_value_formatter=lambda v: f"{v:.0f}",
    margin=50,
    js=[],
)

chart.add("ECDF", step_points)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
