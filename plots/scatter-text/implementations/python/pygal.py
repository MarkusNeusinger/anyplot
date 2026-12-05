"""anyplot.ai
scatter-text: Scatter Plot with Text Labels Instead of Points
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
PRICE = "Price Competitiveness"  # role: x
FEATURES = "Feature Completeness"  # role: y
PRODUCT = "Product"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("products.csv")
PRODUCTS = [
    ("Budget Start-up Kit", 2.1, 3.2),
    ("Standard Pro", 3.5, 2.8),
    ("Premium Suite", 4.2, 4.1),
    ("Full Enterprise", 1.8, 4.5),
    ("Lite Essentials", 3.9, 1.9),
    ("Growth Package", 2.7, 3.7),
    ("Elite Plus", 4.6, 3.3),
    ("Basic Tier", 1.2, 2.1),
    ("Advanced Max", 3.3, 4.8),
    ("Performance Edge", 4.8, 2.5),
    ("Starter", 1.5, 1.4),
    ("Team Plan", 2.4, 2.4),
    ("Solo Lite", 2.9, 1.5),
    ("Scale Up", 3.1, 3.5),
    ("Pro Max", 4.4, 4.7),
    ("Value Pack", 1.1, 3.0),
    ("Core Bundle", 3.0, 2.2),
    ("Edge Plus", 4.1, 2.9),
    ("Ultra Suite", 2.2, 4.9),
    ("Nano Plan", 1.6, 2.8),
    ("Studio", 3.7, 3.9),
    ("Enterprise Max", 4.9, 4.2),
    ("Economy", 2.0, 1.1),
    ("Plus Tier", 2.6, 4.3),
    ("Flex Plan", 3.6, 1.2),
    ("Prime", 4.0, 3.6),
    ("Compact Kit", 1.3, 3.8),
    ("Deluxe Pack", 4.7, 1.6),
]
df = pd.DataFrame(PRODUCTS, columns=[PRODUCT, PRICE, FEATURES])

# Plot
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=60,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=0,  # pygal offsets every printed label by this many px from its point
    value_label_font_size=40,
    value_colors=(INK,),
    stroke_width=2.5,
    opacity="1",
    opacity_hover="1",
)

x_pad = (df[PRICE].max() - df[PRICE].min()) * 0.15
y_pad = (df[FEATURES].max() - df[FEATURES].min()) * 0.15

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title="scatter-text · python · pygal · anyplot.ai",
    x_title=PRICE,
    y_title=FEATURES,
    show_legend=False,
    stroke=False,
    show_dots=True,
    dots_size=0,
    print_labels=True,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.text-overlay text.label{font-weight:bold;text-anchor:middle;dominant-baseline:central}",
    ],
    show_x_guides=True,
    show_y_guides=True,
    range=(df[FEATURES].min() - y_pad, df[FEATURES].max() + y_pad),
    xrange=(df[PRICE].min() - x_pad, df[PRICE].max() + x_pad),
)

chart.add(
    "Products",
    [{"value": (x, y), "label": name} for x, y, name in zip(df[PRICE], df[FEATURES], df[PRODUCT], strict=True)],
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
