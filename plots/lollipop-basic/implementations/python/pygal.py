""" anyplot.ai
lollipop-basic: Basic Lollipop Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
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
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CATEGORY = "Product Category"  # role: category
VALUE = "Sales (units)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Smartphones", "Laptops", "Tablets", "Headphones", "Smartwatches", "Cameras", "Speakers", "Gaming"],
        VALUE: [892, 654, 478, 312, 287, 198, 156, 134],
    }
)

# Plot: horizontal lollipop via one two-point XY series per category, stem from x=0 to the value
rows = df.dropna(subset=[VALUE]).sort_values(VALUE, ascending=False, kind="stable")
categories = rows[CATEGORY].astype(str).tolist()
values = rows[VALUE].tolist()
n = len(categories)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=[IMPRINT_PALETTE[0]] * n,  # basic variant: one color for every stem and marker
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=44,
    stroke_width=6,
    opacity=1,
    opacity_hover=0.9,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title="lollipop-basic · python · pygal · anyplot.ai",
    x_title=VALUE,
    y_title=CATEGORY,
    style=custom_style,
    show_legend=False,
    dots_size=20,
    stroke=True,
    show_x_guides=False,
    show_y_guides=False,
    margin=120,
    xrange=(0, max(values) * 1.1),
    range=(0.5, n + 0.5),
    y_labels=[{"label": cat, "value": n - i} for i, cat in enumerate(categories)],
)
for i, (cat, val) in enumerate(zip(categories, values, strict=True)):
    tip = {
        "label": cat,
        "formatter": lambda _, name=VALUE, v=val: f"{name}: {v:g}",
    }  # hover: category over "Column: value"
    chart.add(cat, [{"value": (0, n - i), "node": {"r": 0}, **tip}, {"value": (val, n - i), **tip}])

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
