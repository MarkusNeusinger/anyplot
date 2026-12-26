"""anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    facet_wrap,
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
IMPRINT_SEQ = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
COLOR_BREAKS = [50, 100, 200, 500, 900]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
VALUE = "Orders per day"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("orders.csv")
rng = np.random.default_rng(42)
dates = pd.date_range(start="2024-01-01", end="2025-12-31", freq="D")
doy = dates.day_of_year.to_numpy()
weekday_factor = np.array([1.35, 0.95, 0.85, 0.85, 0.9, 1.0, 1.25])[dates.day_of_week]
season = np.ones(len(dates))
# Sale days in April, June and September
for month, first_day in [(4, 8), (6, 17), (9, 9)]:
    season[(dates.month == month) & (dates.day >= first_day) & (dates.day < first_day + 5)] *= 1.9
# Rise through November and December, then the drop from Christmas into January
season *= 1 + 2.2 * np.clip((doy - 305) / 30, 0, 1) * (dates.month >= 11)
season *= np.where((dates.month == 12) & (dates.day >= 24) | (dates.month == 1) & (dates.day <= 5), 0.3, 1.0)
season *= np.where((dates.month == 1) & (dates.day > 5) & (dates.day <= 20), 0.6, 1.0)
season *= np.where(dates.year == 2025, 1.1, 1.0)
raw = 150 * weekday_factor * season * rng.lognormal(0, 0.12, len(dates))
# The peak is Monday 1 December 2025; scale all days to 40 to 900 orders
raw[dates == "2025-12-01"] = raw.max() * 1.05
orders = 40 + (raw - raw.min()) / (raw.max() - raw.min()) * 860
df = pd.DataFrame({DATE: dates, VALUE: orders.round().astype(int)})

# Plot: reads only df and the constants above
dates = pd.to_datetime(df[DATE])
df["year"] = dates.dt.year.astype(str)
# Every grid starts on the Monday of the week that holds the year's first day
grid_start = dates.groupby(dates.dt.year).transform("min")
grid_start = grid_start - pd.to_timedelta(grid_start.dt.day_of_week, unit="D")
df["week"] = (dates - grid_start).dt.days // 7 + 1
df["weekday"] = pd.Categorical(dates.dt.day_of_week.map(lambda d: WEEKDAYS[d]), categories=WEEKDAYS[::-1], ordered=True)
df["month"] = dates.dt.month
df["month_name"] = dates.dt.strftime("%b")

# Month names sit on one line above the top row, at the first week each month appears in its year
month_labels = df.groupby(["year", "month"], sort=False).agg(week=("week", "min"), month_name=("month_name", "first"))
month_labels = month_labels.reset_index()
month_labels["top_row"] = WEEKDAYS[0]

plot = (
    ggplot(df, aes(x="week", y="weekday", fill=VALUE))
    + geom_tile(color=PAGE_BG, size=0.4)
    + geom_text(
        month_labels,
        aes(x="week", y="top_row", label="month_name"),
        inherit_aes=False,
        nudge_y=0.65,
        ha="left",
        va="bottom",
        size=9,
        color=INK_SOFT,
    )
    + facet_wrap("year", ncol=1)
    + scale_fill_gradientn(
        colors=[c for _, c in IMPRINT_SEQ],
        values=[p for p, _ in IMPRINT_SEQ],
        trans="sqrt",
        limits=(0, df[VALUE].max()),
        breaks=COLOR_BREAKS,
        na_value=PAGE_BG,
    )
    + scale_x_continuous(breaks=[], expand=(0, 0.5, 0, 0.5))
    + scale_y_discrete(expand=(0, 0.6, 0, 1.4))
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
        strip_text=element_text(size=11, weight="bold", color=INK, ha="left"),
        strip_background=element_blank(),
        legend_position="bottom",
        legend_title_position="top",
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key_width=330,
        legend_key_height=10,
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_spacing_y=0.02,
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    )
)

ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
