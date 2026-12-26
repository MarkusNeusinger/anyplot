"""anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""
# ruff: noqa: F405

import math
import os
import shutil

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
TILE_EDGE = "#8C8B84"

# Imprint diverging ramp for fields: blue for below normal, the page color at 0, red for above
COLD, WARM = "#4467A3", "#AE3030"

# Constants
WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
BLOCK_PITCH = 11  # rows per year block: year line, month line, seven weekdays, gap

# Columns: set these to your table's column names
DATE = "Date"  # role: date
ANOMALY = "Temperature against normal (°C)"  # role: value
WEEK = "Week"  # role: extra
ROW = "Row"  # role: extra
DATE_TEXT = "Day"  # role: extra
VALUE_TEXT = "Reading"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
rng = np.random.default_rng(7)
dates = pd.date_range(start="2024-01-01", end="2025-12-31", freq="D")

# Daily mean temperature minus the normal in an invented town: an AR(1) series gives
# warm and cold spells of several days, with day-to-day noise on top
shock = rng.normal(0, 1.9, len(dates))
spell = np.zeros(len(dates))
for i in range(1, len(dates)):
    spell[i] = 0.88 * spell[i - 1] + shock[i]
anomaly = np.clip(spell + rng.normal(0, 0.8, len(dates)), -9, 9).round(1)

df = pd.DataFrame({DATE: dates, ANOMALY: anomaly})

# Plot: reads only df and the constants above
years = sorted(df[DATE].dt.year.unique())
year_index = df[DATE].dt.year.map({year: k for k, year in enumerate(years)})
weekday = df[DATE].dt.day_of_week  # 0 = Monday
year_start = df[DATE].dt.to_period("Y").dt.start_time
grid_start = year_start - pd.to_timedelta(year_start.dt.day_of_week, unit="D")  # Monday on or before Jan 1
df[WEEK] = (df[DATE] - grid_start).dt.days // 7
df[ROW] = year_index * BLOCK_PITCH + weekday
df[DATE_TEXT] = df[DATE].map(lambda d: f"{d:%a}, {d:%b} {d.day}, {d.year}")
df[VALUE_TEXT] = df[ANOMALY].map(lambda v: f"{v:.1f} °C")

# Month names sit over the column where each month's first day falls; the year over its block
first_days = df.groupby(df[DATE].dt.to_period("M")).head(1)
month_labels = pd.DataFrame(
    {
        "x": first_days[WEEK] - 0.5,
        "y": first_days[ROW] - first_days[DATE].dt.day_of_week - 1,
        "label": first_days[DATE].dt.strftime("%b"),
    }
)
year_labels = pd.DataFrame(
    {"x": -0.5, "y": [k * BLOCK_PITCH - 2.4 for k in range(len(years))], "label": [str(y) for y in years]}
)

# Symmetric color limits from the data, ticks every 4 units of the data's magnitude (4 °C here)
limit = float(df[ANOMALY].abs().max())
tick_step = 4 * 10 ** math.floor(math.log10(limit))
n_ticks = int(limit // tick_step)
bar_breaks = [k * tick_step for k in range(-n_ticks, n_ticks + 1)]

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid=element_blank(),
    axis_ticks=element_blank(),
    axis_line=element_blank(),
    axis_title=element_blank(),
    axis_text_x=element_blank(),
    axis_tooltip=element_blank(),
    plot_title=element_text(color=INK, size=16, hjust=0.5),
    axis_text=element_text(color=INK_SOFT, size=10),
    legend_position="bottom",
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=12),
)

plot = (
    ggplot(df, aes(x=WEEK, y=ROW, fill=ANOMALY))
    + geom_tile(
        tooltips=layer_tooltips().line(f"@{{{DATE_TEXT}}}").line(f"@{{{VALUE_TEXT}}}"),
        color=TILE_EDGE,
        size=0.15,
        width=1,
        height=1,
    )
    + geom_text(aes(x="x", y="y", label="label"), data=month_labels, color=INK_SOFT, size=5, hjust=0, tooltips="none")
    + geom_text(
        aes(x="x", y="y", label="label"), data=year_labels, color=INK, size=7, hjust=0, fontface="bold", tooltips="none"
    )
    + scale_fill_gradient2(low=COLD, mid=PAGE_BG, high=WARM, midpoint=0, limits=[-limit, limit], breaks=bar_breaks)
    + scale_y_reverse(
        breaks=[k * BLOCK_PITCH + d for k in range(len(years)) for d in range(7)], labels=WEEKDAY_NAMES * len(years)
    )
    + scale_x_continuous(expand=[0, 0.6])
    + guides(fill=guide_colorbar(barwidth=300, barheight=14))
    + coord_fixed(ratio=1)
    + labs(title="heatmap-calendar · python · letsplot · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

# A fixed aspect leaves transparent strips at the canvas edges: the one-panel grid paints them
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save as PNG and HTML
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")

# Clean up lets-plot-images directory if created
if os.path.exists("lets-plot-images"):
    shutil.rmtree("lets-plot-images")
