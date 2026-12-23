""" anyplot.ai
bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import math
import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: columns take position 1, the line position 2
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
WIDTH, HEIGHT = 3200, 1800
BAR_SHARE = 0.62  # share of each period's slot the column fills
NICE_STEPS = (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10)  # mantissas for round tick steps

# Columns: set these to your table's column names
MONTH = "Month (2025)"  # role: period
VISITORS = "Gallery visitors (thousand)"  # role: bar_value
VISIT_LENGTH = "Average visit length (minutes)"  # role: line_value

# Data: replace this block with your own table, for example df = pd.read_csv("museum_visits.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        VISITORS: [38.4, 41.2, 52.7, 61.3, 67.9, 74.6, 92.1, 98.4, 70.2, 58.8, 47.5, 63.1],
        VISIT_LENGTH: [96.5, 98.2, 93.8, 90.6, 87.9, 83.4, 75.8, 72.6, 84.9, 91.7, 95.3, 88.6],
    }
)


# Plot: reads only df and the constants above
def nice_step(span, count):
    """The smallest round step (a NICE_STEPS mantissa times a power of ten) that covers span in count steps."""
    raw = span / count if span > 0 else 1.0
    power = 10 ** math.floor(math.log10(raw))
    return next(m * power for m in NICE_STEPS if m * power >= raw)


periods = df[MONTH].astype("string").fillna("").tolist()
n = len(df)
bars = pd.to_numeric(df[VISITORS], errors="coerce")
line = pd.to_numeric(df[VISIT_LENGTH], errors="coerce")

# Left axis: zero to a round top over the tallest column
tick_count = 5
left_step = nice_step(bars.max(), tick_count)
left_ticks = [i * left_step for i in range(tick_count + 1)]
while left_ticks[-1] < bars.max():
    left_ticks.append(left_ticks[-1] + left_step)
steps = len(left_ticks) - 1

# Right axis: its own round range around the line's data, sharing the left tick positions
right_step = nice_step(line.max() - line.min(), steps)
right_low = math.floor(line.min() / right_step) * right_step
while right_low + steps * right_step < line.max():
    right_step = nice_step(right_step * steps * 1.01, steps)
    right_low = math.floor(line.min() / right_step) * right_step
right_high = right_low + steps * right_step

# Columns as one thick vertical segment per period, from zero to the value
bar_width = BAR_SHARE * (WIDTH - 620) / n
bar_points = []
for i, value in enumerate(bars):
    bar_points += [(i, 0), (i, None if pd.isna(value) else float(value)), (None, None)]
line_points = [(i, None if pd.isna(value) else float(value)) for i, value in enumerate(line)]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=2.5,
    stroke_opacity="1",
    stroke_opacity_hover="1",
)

title = "bar-line-dual-axis · python · pygal · anyplot.ai"
chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=custom_style,
    title=title,
    x_title=MONTH,
    y_title=VISITORS,
    xrange=(-0.5, n - 0.5),
    range=(0, left_ticks[-1]),
    secondary_range=(right_low, right_high),
    y_labels=left_ticks,
    x_labels=[{"value": i, "label": period} for i, period in enumerate(periods)],
    show_x_guides=False,
    show_y_guides=True,
    allow_interruptions=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=40,
    margin_right=200,
    margin_top=40,
    spacing=30,
    truncate_legend=-1,
    value_formatter=lambda v: f"{v:g}",
    css=[
        "file://style.css",
        "file://graph.css",
        # pygal's .reactive rule sets one stroke width for every series; the columns need their own
        f"inline:.serie-0 .line {{stroke-width: {bar_width:.1f}px !important; stroke-linecap: butt;}}",
        "inline:.serie-1 .line {stroke-width: 9px !important; stroke-linejoin: round;}",
        "inline:.axis.x path {stroke-opacity: 0 !important;}",
        "inline:.axis.y .guides path {stroke-opacity: 0.45 !important;}",
        "inline:.titles .title:not(.plot_title) {font-size: 56px !important;}",
        f"inline:.titles .title[transform] {{fill: {IMPRINT_PALETTE[0]} !important;}}",
    ],
)

chart.add(VISITORS, bar_points, show_dots=False)
chart.add(VISIT_LENGTH, line_points, secondary=True, dots_size=16)

# The right axis title: pygal titles the primary y axis only, so the secondary one is added to the SVG
right_title_x = WIDTH - 80
right_title_y = 40 + 66 + (HEIGHT - 40 - 66 - 330) / 2


def add_right_title(root):
    """Append the secondary axis title as one rotated SVG text in the line's color."""
    label = root.makeelement(
        "{http://www.w3.org/2000/svg}text",
        {
            "x": str(right_title_x),
            "y": str(right_title_y),
            "transform": f"rotate(90 {right_title_x} {right_title_y})",
            "text-anchor": "middle",
            "font-size": "56",
            "font-family": custom_style.font_family,
            "fill": IMPRINT_PALETTE[1],
        },
    )
    label.text = VISIT_LENGTH
    root.append(label)
    return root


chart.add_xml_filter(add_right_title)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
