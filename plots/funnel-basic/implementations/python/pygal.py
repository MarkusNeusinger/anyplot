"""anyplot.ai
funnel-basic: Basic Funnel Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-24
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

# Imprint palette — first series is ALWAYS brand green (#009E73)
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
STAGE = "Stage"  # role: stage
CHILDREN = "Children"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("funnel.csv")
# Swimming course funnel, stages ordered largest (top) to smallest (bottom)
df = pd.DataFrame(
    {
        STAGE: ["Joined the course", "Swam 25 m", "Bronze badge", "Silver badge", "Gold badge"],
        CHILDREN: [1260, 1130, 570, 390, 270],
    }
)

# Plot: reads only df and the constants above
stages = df[STAGE].tolist()
values = df[CHILDREN].tolist()
base_value = max(values)
n_stages = len(stages)

# Text on each segment: dark ink on the light fills, light ink on the dark ones
ON_FILL = ("#1A1A17", "#1A1A17", "#FAF8F1", "#1A1A17", "#FAF8F1", "#1A1A17", "#FAF8F1", "#1A1A17")

# Style: pygal's Style carries every theme token. Font sizes are unitless and
# render straight onto the 3200-px source grid.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=("transparent", *(IMPRINT_PALETTE[i % 8] for i in range(n_stages))),
    value_colors=(INK, *(ON_FILL[i % 8] for i in range(n_stages))),
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=56,
    value_font_size=44,
    tooltip_font_size=40,
    opacity=1,
    stroke_opacity=0,
)

# Plot: a funnel is stacked bars lying down: a transparent offset series pushes
# every stage's bar to the middle, so each bar is centered on one vertical axis
# with a width proportional to its value. The stage names are the y labels;
# pygal draws the first row at the bottom, so the rows run smallest to largest.
chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    title="Young Swimmers · funnel-basic · python · pygal · anyplot.ai",
    x_title="Children (share of those who joined)",
    style=custom_style,
    print_values=True,
    print_values_position="center",
    margin=60,
    margin_top=150,
    show_legend=False,
    show_x_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    range=(0, base_value),
    x_labels=stages[::-1],
    inverse_y_axis=False,
    spacing=60,
    rounded_bars=0,
)

# Series 0 is the invisible offset; each stage then gets a series of its own,
# filled only in its own row, so it takes its own color and label color.
chart.add("", [{"value": (base_value - v) / 2, "formatter": lambda _: ""} for v in values[::-1]])
for i, (stage, value) in enumerate(zip(stages, values, strict=True)):
    row = [{"value": None, "formatter": lambda _: ""} for _ in range(n_stages)]
    row[n_stages - 1 - i] = {"value": value, "formatter": lambda v: f"{v:,.0f}  ({v / base_value * 100:.0f}%)"}
    chart.add(stage, row)

# Save: theme-suffixed PNG (cairosvg) plus interactive HTML (pygal is interactive)
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
