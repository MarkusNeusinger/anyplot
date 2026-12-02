"""anyplot.ai
bar-grouped: Grouped Bar Chart
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first series is always brand green
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: category
TIER = "Subscription tier"  # role: group
REVENUE = "Quarterly Revenue ($M)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
# Quarterly recurring revenue by subscription tier ($M); Enterprise growth
# outpaces the other tiers, telling an adoption story through the data itself.
df = pd.DataFrame(
    {
        QUARTER: ["Q1", "Q2", "Q3", "Q4"] * 3,
        TIER: ["Starter"] * 4 + ["Professional"] * 4 + ["Enterprise"] * 4,
        REVENUE: [1.8, 1.9, 2.0, 2.1, 2.4, 2.9, 3.6, 4.4, 1.2, 1.9, 2.8, 4.1],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=QUARTER, columns=TIER, values=REVENUE, sort=False)
top = np.nanmax(table.to_numpy())
tick_step = 10 ** np.floor(np.log10(top / 4))  # a power of ten giving 4 to 10 ticks
y_ticks = (np.arange(np.ceil(top / tick_step) + 1) * tick_step).tolist()

# Style — theme-adaptive chrome, Imprint palette, sizing tuned for 3200x1800
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    # pygal auto-picks black/white per-bar for print_values based on bar
    # fill lightness, ignoring the theme — force the theme ink color so
    # value labels (drawn above the bar, on the page background) stay
    # legible on both surfaces.
    value_colors=(INK,) * len(table.columns),
    # pygal's graph.css ships guide_stroke_color="black" and layers it over
    # style.css's foreground_subtle rule for the same selector, so gridlines
    # render pure black regardless of theme unless overridden here — nearly
    # invisible against the near-black dark-theme background.
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    title_font_size=66,
    label_font_size=50,
    major_label_font_size=50,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity=0.92,
    opacity_hover=1.0,
)

# Chart — grouped bars, y-axis grid only, bottom legend to keep the plot area
# uncluttered. Explicit y_labels (with all of them forced major via
# y_labels_major_count) give the axis a real scale — pygal's auto-picked
# major labels can otherwise collapse to just "$0.0M" at the origin.
chart = pygal.Bar(
    width=3200,
    height=1800,
    style=custom_style,
    title="bar-grouped · python · pygal · anyplot.ai",
    x_title=QUARTER,
    y_title=REVENUE,
    show_x_guides=False,
    show_y_guides=True,
    y_labels=y_ticks,
    y_labels_major_count=len(y_ticks),
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=32,
    margin=60,
    spacing=50,
    print_values=True,
    print_values_position="top",
    value_formatter=lambda x: f"${x:.1f}M",
    tooltip_border_radius=10,
)
chart.x_labels = table.index.tolist()
for tier in table.columns:
    chart.add(str(tier), table[tier].tolist())

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
