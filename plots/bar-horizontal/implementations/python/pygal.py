"""anyplot.ai
bar-horizontal: Horizontal Bar Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import math
import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1

CATEGORY = "Product category"  # role: category
VALUE = "Revenue ($M)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
# Retail revenue by product category, sorted descending for ranking display
df = pd.DataFrame(
    {
        CATEGORY: [
            "Electronics",
            "Apparel",
            "Home & Furniture",
            "Groceries",
            "Health & Beauty",
            "Sporting Goods",
            "Toys & Games",
            "Books & Media",
            "Automotive",
            "Garden & Outdoor",
        ],
        VALUE: [842.6, 615.3, 498.7, 437.2, 356.8, 289.4, 214.5, 156.9, 128.3, 97.6],
    }
)

# Plot
# Title fontsize scales with title length (formula: prompts/plot-generator.md)
TITLE = "Retail Revenue by Category · bar-horizontal · python · pygal · anyplot.ai"
_ratio = 67 / len(TITLE) if len(TITLE) > 67 else 1.0
title_font_size = max(44, round(66 * _ratio))

# Custom style with theme-adaptive colors, sized for the 3200x1800 canvas
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(BRAND,),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity="1",
    opacity_hover="1",
)

# Create horizontal bar chart - ultra-minimal, no x-axis guides
chart = pygal.HorizontalBar(
    width=3200,
    height=1800,
    style=custom_style,
    title=TITLE,
    x_title=VALUE,
    show_legend=False,
    show_y_guides=False,
    show_x_guides=False,
    spacing=20,
    margin=40,
    margin_left=280,
    margin_right=140,
    margin_top=100,
    margin_bottom=100,
    print_values=True,
    print_values_position="end",
    value_formatter=lambda x: f"${x:,.1f}M",
    truncate_label=-1,
)

# Add data as single series. pygal.HorizontalBar transposes axes internally,
# so x_labels carries the category axis and y_labels the value-tick axis.
chart.add(VALUE, df[VALUE].tolist())
chart.x_labels = df[CATEGORY].tolist()
axis_max = math.ceil(df[VALUE].max() / 150) * 150
chart.range = (0, axis_max)
chart.y_labels = [{"value": v, "label": str(v)} for v in range(0, axis_max + 1, 150)]

# Save outputs
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
