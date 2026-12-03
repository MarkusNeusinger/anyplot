"""anyplot.ai
scatter-annotated: Annotated Scatter Plot with Text Labels
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-13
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
COMPANY = "Company"  # role: label
MARKET_CAP = "Market Cap (Billion $)"  # role: x
REVENUE = "Annual Revenue (Billion $)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("companies.csv")
df = pd.DataFrame(
    {
        COMPANY: [
            "TechFlow",
            "DataPrime",
            "CloudNine",
            "NetWave",
            "CodeSphere",
            "ByteLogic",
            "SoftEdge",
            "DevStack",
            "AppForge",
            "WebCore",
            "CyberLink",
            "DigiTech",
        ],
        MARKET_CAP: [18.4, 52.7, 83.1, 112.6, 148.9, 27.3, 61.8, 96.4, 129.5, 37.9, 71.2, 9.6],
        REVENUE: [15.6, 21.3, 38.6, 24.1, 52.8, 7.4, 17.5, 44.2, 30.7, 14.8, 12.9, 3.1],
    }
)

# Plot: reads only df and the constants above
x_pad = df[MARKET_CAP].max() * 0.08
y_pad = df[REVENUE].max() * 0.12

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    value_colors=(INK,),
    opacity=".7",
    opacity_hover=".9",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=38,
    stroke_width=2.5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="scatter-annotated · python · pygal · anyplot.ai",
    x_title=MARKET_CAP,
    y_title=REVENUE,
    show_legend=False,
    show_x_guides=True,
    show_y_guides=True,
    stroke=False,
    dots_size=18,
    print_values=True,
    print_values_position="top",
    range=(0, df[REVENUE].max() + y_pad),
    xrange=(0, df[MARKET_CAP].max() + x_pad),
)

points = [
    {"value": (x, y), "label": name, "formatter": lambda _, n=name: n}
    for name, x, y in zip(df[COMPANY], df[MARKET_CAP], df[REVENUE], strict=True)
]
chart.add("Companies", points)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
