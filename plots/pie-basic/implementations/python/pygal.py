"""anyplot.ai
pie-basic: Basic Pie Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import math
import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per slice in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SERVICE = "Service"  # role: category
SHARE = "Market share (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("shares.csv")
# Invented market shares of a fictional streaming video market
df = pd.DataFrame(
    {
        SERVICE: ["Streamoor", "Cineharbor", "Vidalune", "Plotwick", "Reelbank", "Others"],
        SHARE: [29.5, 22.2, 18.6, 14.1, 7.8, 7.8],
    }
)

# Plot
title = "Streaming Video Market · pie-basic · python · pygal · anyplot.ai"
n = len(title)
title_font_size = max(44, round(66 * 67 / n)) if n > 67 else 66


def label_ink(hex_color):
    """Dark ink on light fills, white on dark fills, by relative luminance."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return "#1A1A17" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 140 else "#FFFFFF"


custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity="1",
    opacity_hover="0.9",
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    value_colors=tuple(label_ink(c) for c in IMPRINT_PALETTE),
    stroke_width=2.5,
)

chart = pygal.Pie(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    inner_radius=0,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=36,
    print_values=True,
    print_labels=False,
    print_values_position="center",
    value_formatter=lambda x: f"{x:.1f}%",
    margin=80,
    margin_bottom=120,
    truncate_legend=-1,
    # pygal writes text-anchor="left" (invalid), so the values start at the slice middle; center them on it
    css=["file://style.css", "file://graph.css", "inline:.value{text-anchor:middle;dominant-baseline:central}"],
)

EXPLODE_PX = 80
largest = df[SHARE].idxmax()
for i, (service, value) in enumerate(zip(df[SERVICE], df[SHARE], strict=True)):
    # Page-colored stroke gives a clean gap between slices in both themes
    slice_data = {"value": value, "style": f"stroke: {PAGE_BG}; stroke-width: 4"}
    # Pull the largest slice out along its own middle line, so both neighbors keep the same gap
    if i == largest:
        middle = (df[SHARE].iloc[:i].sum() + value / 2) / df[SHARE].sum() * 2 * math.pi
        dx, dy = EXPLODE_PX * math.sin(middle), -EXPLODE_PX * math.cos(middle)
        slice_data["node"] = {"transform": f"translate({dx:.1f}, {dy:.1f})"}
    chart.add(str(service), [slice_data])

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
