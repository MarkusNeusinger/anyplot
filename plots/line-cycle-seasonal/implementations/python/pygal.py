""" anyplot.ai
line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
Library: pygal 3.1.3 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-01
"""

import os
import sys

import numpy as np
import pandas as pd


# Prevent the local pygal.py from shadowing the installed pygal package
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)

import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the subseries, position 2 for the group means
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
TREND_COLOR = IMPRINT_PALETTE[0]
MEAN_COLOR = IMPRINT_PALETTE[1]

# Column constants
SEASON = "Month"  # role: season
CYCLE = "Year"  # role: cycle
VALUE = "Average Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
# Monthly average temperatures (°C), Berlin-like climate, 2015–2024
np.random.seed(42)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
month_base = np.array([1.3, 2.7, 6.5, 11.5, 16.0, 19.2, 21.3, 21.0, 16.2, 10.8, 5.6, 2.2])
year_list = list(range(2015, 2025))
warming_rate = 0.08  # °C per year
noise = np.random.normal(0, 1.1, size=(len(year_list), len(month_names)))
df = pd.DataFrame(
    {
        SEASON: np.tile(month_names, len(year_list)),
        CYCLE: np.repeat(year_list, len(month_names)),
        VALUE: (month_base[None, :] + np.arange(len(year_list))[:, None] * warming_rate + noise).ravel().round(2),
    }
)

# Plot
table = df.pivot_table(index=CYCLE, columns=SEASON, values=VALUE, sort=False)
seasons = table.columns.tolist()
n_cycles = len(table.index)

# Title with font size scaled to length (floor: 44)
title = "Monthly Temperature Cycle · line-cycle-seasonal · python · pygal · anyplot.ai"
n_ch = len(title)
title_font = max(44, round(66 * 67 / n_ch)) if n_ch > 67 else 66

# One color per series: the subseries first, then the group means
palette_colors = tuple([TREND_COLOR] * len(seasons) + [MEAN_COLOR] * len(seasons))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=palette_colors,
    title_font_size=title_font,
    label_font_size=52,
    major_label_font_size=52,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

# Heavier stroke for the mean series (color classes after the subseries); stroke_style alone is not drawn
mean_css = "".join(f".color-{len(seasons) + k} .line {{stroke-width: 10px !important}}" for k in range(len(seasons)))

# XY chart: season g occupies x in [g, g + 1); its cycles sit at g + i / (n_cycles + 2), leaving a gap to the next group
chart = pygal.XY(
    css=["file://style.css", "file://graph.css", f"inline:{mean_css}"],
    style=custom_style,
    width=3200,
    height=1800,
    title=title,
    x_title=SEASON,
    y_title=VALUE,
    show_dots=True,
    dots_size=5,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=True,
)
chart.x_labels = seasons

# Subseries: one connected line per season in chronological order
for g, season in enumerate(seasons):
    chart.add(season, [(g + i / (n_cycles + 2), float(v)) for i, v in enumerate(table[season])])

# Group means: one solid heavier horizontal line per season over the span of its points
for g, season in enumerate(seasons):
    mean = round(float(table[season].mean()), 2)
    chart.add(f"Mean {season}", [(g, mean), (g + (n_cycles - 1) / (n_cycles + 2), mean)], show_dots=False)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
