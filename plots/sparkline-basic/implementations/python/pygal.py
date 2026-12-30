"""anyplot.ai
sparkline-basic: Basic Sparkline
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — data colors stay constant across themes
BRAND = "#009E73"  # position 1 — sparkline trend line
PEAK = "#4467A3"  # position 3 — blue dot marks the high point
TROUGH = "#AE3030"  # position 5 — matte red dot marks the low point

# Column constants
SALES = "Daily sales (units)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        SALES: [65, 72, 80, 85, 78, 70, 60, 52, 45, 50, 58, 68, 82, 95, 105]
        + [100, 88, 75, 65, 58, 62, 70, 78, 85, 80, 72, 65, 60, 55, 58]
    }
)

# Plot
values = df[SALES].tolist()

# Locate extrema to highlight with colored dots
max_idx = int(df[SALES].idxmax())
min_idx = int(df[SALES].idxmin())
max_val = values[max_idx]
min_val = values[min_idx]

# Sparkline style — pure visualization: no axes, ticks, guides or legend.
# foreground_strong drives the title, so it must carry the theme ink (the
# previous version set it transparent, which hid the title entirely).
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(BRAND, BRAND, PEAK, TROUGH),
    title_font_size=66,
    label_font_size=1,
    major_label_font_size=1,
    legend_font_size=1,
    value_font_size=1,
    tooltip_font_size=20,  # hover text on the dots: about half the title size
    stroke_width=8,
    opacity=0.18,  # soft area fill under the trend line
    opacity_hover=0.30,
)

# Compress the line into a wide, short band centered in the 3200×1800 canvas so
# it reads as a true sparkline (~4.5:1) while honoring the fixed output size.
chart = pygal.Line(
    width=3200,
    height=1800,
    style=custom_style,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_legend=False,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.series.serie-0 .line { stroke: none; }",  # fill series: area only, no outline
    ],
    show_dots=False,
    print_values=False,
    fill=True,
    margin_top=560,
    margin_bottom=560,
    margin_left=70,
    margin_right=70,
    dots_size=28,
    title="sparkline-basic · python · pygal · anyplot.ai",
)

# Soft fill under the trend: its own series without a stroke, so no vertical
# edge is drawn at the left and right ends of the area
chart.add("", values, fill=True, show_dots=False)

# Trend line: the 30 values only, no fill
chart.add("", values, fill=False, show_dots=False)

# High point — single blue dot, no line, no fill
peak_series = [None] * len(values)
peak_series[max_idx] = max_val
chart.add("", peak_series, stroke=False, show_dots=True, fill=False)

# Low point — single red dot, no line, no fill
trough_series = [None] * len(values)
trough_series[min_idx] = min_val
chart.add("", trough_series, stroke=False, show_dots=True, fill=False)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
