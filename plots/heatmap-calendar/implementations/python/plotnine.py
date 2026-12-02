"""anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-07-23
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    ggsave,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_discrete,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (single-polarity ramp for cells that fill the plot, per theme)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
IMPRINT_SEQ = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
VALUE = "Contributions"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
np.random.seed(42)
dates = pd.date_range(start="2024-01-01", end="2024-12-31", freq="D")
values = []
for date in dates:
    base = np.random.poisson(5)
    if date.day_of_week >= 5:
        base = int(base * 0.3)
    if date.month in [3, 4, 9, 10]:
        base = int(base * 1.5)
    if date.month in [7, 8]:
        base = int(base * 0.5)
    if np.random.random() < 0.15:
        base = 0
    values.append(max(0, base))
df = pd.DataFrame({DATE: dates, VALUE: values})

# Plot: reads only df and the constants above
dates = pd.to_datetime(df[DATE])
grid_start = dates.min() - pd.to_timedelta(dates.min().day_of_week, unit="D")
df["week"] = (dates - grid_start).dt.days // 7 + 1
df["weekday"] = pd.Categorical(dates.dt.day_of_week.map(lambda d: WEEKDAYS[d]), categories=WEEKDAYS[::-1], ordered=True)
df["month"] = dates.dt.month
df["month_name"] = dates.dt.strftime("%b")

# Zero-activity days become NA so they blend with the panel background
df["shown"] = df[VALUE].where(df[VALUE] > 0)

# Month labels sit above the top row, at the first week each month appears
month_labels = df.groupby("month", sort=False).agg(week=("week", "min"), month_name=("month_name", "first"))
month_labels["top_row"] = WEEKDAYS[0]

plot = (
    ggplot(df, aes(x="week", y="weekday", fill="shown"))
    + geom_tile(color=PAGE_BG, size=0.4)
    + geom_text(
        month_labels,
        aes(x="week", y="top_row", label="month_name"),
        inherit_aes=False,
        nudge_y=0.9,
        ha="left",
        va="bottom",
        size=8,
        color=INK_SOFT,
    )
    + scale_fill_gradientn(
        colors=[c for _, c in IMPRINT_SEQ], values=[p for p, _ in IMPRINT_SEQ], na_value=PAGE_BG, name=VALUE
    )
    + scale_x_continuous(breaks=[], expand=(0, 0.5, 0, 2))
    + scale_y_discrete(expand=(0, 0.6, 0, 1))
    + labs(x="", y="", title="heatmap-calendar · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text_x=element_blank(),
        axis_ticks_major_x=element_blank(),
        axis_text_y=element_text(size=9, color=INK_SOFT),
        plot_title=element_text(size=12, weight="bold", color=INK),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    )
)

ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
