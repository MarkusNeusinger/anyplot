"""anyplot.ai
stock-event-flags: Stock Chart with Event Flags
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_line,
    geom_point,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_shape_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Constants
# Semantic Imprint colors: Dividend→green (income), Earnings→blue (reporting), News→ochre, Split→red (major change)
EVENT_COLORS = {"Earnings": "#4467A3", "Dividend": IMPRINT_PALETTE[0], "News": "#BD8233", "Split": "#AE3030"}
EVENT_SHAPES = {"Earnings": 18, "Dividend": 16, "News": 17, "Split": 15}  # diamond, circle, triangle, square
TIERS = (0.36, 0.47, 0.58)  # staggered flag heights as shares of the price range

# Columns: set these to your table's column names
DATE = "Date"  # role: date
CLOSE = "Stock Price ($)"  # role: close
EVENT_DATE = "Event date"  # role: event_date
EVENT_TYPE = "Event Type"  # role: event_type
EVENT_LABEL = "Event label"  # role: event_label
SPAN_START = "Window start"  # role: extra
SPAN_END = "Window end"  # role: extra
FLAG_Y = "Flag height"  # role: extra
BAND_YMIN = "Band bottom"  # role: extra
BAND_YMAX = "Band top"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
# One row per trading day; event columns are filled on the trading day of each event
np.random.seed(42)
n_days = 180
dates = pd.date_range(start="2024-01-02", periods=n_days, freq="B")
returns = np.random.normal(0.0005, 0.018, n_days)
df = pd.DataFrame({DATE: dates, CLOSE: 150 * np.cumprod(1 + returns)})

events = [
    ("2024-01-25", "Earnings", "Q4 Beat"),
    ("2024-02-15", "Dividend", "Div $0.25"),
    ("2024-03-20", "News", "Product Launch"),
    ("2024-04-25", "Earnings", "Q1 Earnings"),
    ("2024-05-10", "Dividend", "Div $0.25"),
    ("2024-06-05", "News", "Analyst Upgrade"),
    ("2024-07-25", "Earnings", "Q2 Miss"),
    ("2024-08-15", "Dividend", "Div $0.28"),
    ("2024-09-12", "Split", "2:1 Split"),
]
df[[EVENT_DATE, EVENT_TYPE, EVENT_LABEL]] = None
df[EVENT_DATE] = pd.NaT
for event_date, event_type, event_label in events:
    row = (df[DATE] - pd.Timestamp(event_date)).abs().idxmin()  # nearest trading day
    df.loc[row, [EVENT_DATE, EVENT_TYPE, EVENT_LABEL]] = [df.loc[row, DATE], event_type, event_label]
df[EVENT_DATE] = pd.to_datetime(df[EVENT_DATE])

# The Q2 miss is an extended event: the window around it is shaded
df[[SPAN_START, SPAN_END]] = pd.NaT
miss = df.index[df[EVENT_LABEL] == "Q2 Miss"][0]
df.loc[miss, SPAN_START] = df.loc[miss, DATE] - pd.Timedelta(days=30)
df.loc[miss, SPAN_END] = df.loc[miss, DATE] + pd.Timedelta(days=16)
df[[SPAN_START, SPAN_END]] = df[[SPAN_START, SPAN_END]].apply(pd.to_datetime)

# Plot
price_range = df[CLOSE].max() - df[CLOSE].min()
y_min = df[CLOSE].min() - price_range * 0.05
events_df = df.dropna(subset=[EVENT_TYPE]).copy()
events_df[FLAG_Y] = [p + TIERS[i % len(TIERS)] * price_range for i, p in enumerate(events_df[CLOSE])]
y_max = events_df[FLAG_Y].max() + price_range * 0.12

band = df.dropna(subset=[SPAN_START]).copy()
band[BAND_YMIN] = y_min
band[BAND_YMAX] = y_max
band[EVENT_LABEL] = band[EVENT_LABEL] + " window"

# One tick per month, from the data's date range
month_starts = pd.date_range(df[DATE].min().replace(day=1), df[DATE].max(), freq="MS")

title = "stock-event-flags · python · letsplot · anyplot.ai"
n_title = len(title)
title_fontsize = round(16 * 67 / n_title) if n_title > 67 else 16

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=title_fontsize),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=11),
    legend_position="right",
    axis_tooltip="blank",
)

plot = (
    ggplot()
    + geom_rect(
        aes(xmin=SPAN_START, xmax=SPAN_END, ymin=BAND_YMIN, ymax=BAND_YMAX),
        data=band,
        fill="#AE3030",
        alpha=0.09,
        color="#AE3030",
        size=0,
        tooltips="none",
    )
    + geom_text(
        aes(x=SPAN_START, y=BAND_YMAX, label=EVENT_LABEL),
        data=band,
        hjust=0,
        vjust=1.4,
        nudge_x=86400000 * 1.5,
        size=4,
        color=INK_SOFT,
        fontface="italic",
    )
    + geom_area(aes(x=DATE, y=CLOSE), data=df, fill=INK_SOFT, alpha=0.12, tooltips="none")
    + geom_line(
        aes(x=DATE, y=CLOSE),
        data=df,
        color=INK_SOFT,
        size=1.3,
        tooltips=layer_tooltips().format("^x", "%d %b %Y").format("^y", ".2f").line("^x, $^y"),
    )
    + geom_segment(
        aes(x=EVENT_DATE, y=CLOSE, xend=EVENT_DATE, yend=FLAG_Y),
        data=events_df,
        color=INK_MUTED,
        size=0.5,
        linetype="dashed",
    )
    + geom_point(
        aes(x=EVENT_DATE, y=FLAG_Y, color=EVENT_TYPE, shape=EVENT_TYPE, group=CLOSE),
        data=events_df,
        size=6,
        tooltips=layer_tooltips()
        .format("^x", "%d %b %Y")
        .format("^group", ".2f")
        .title(f"@{{{EVENT_TYPE}}}")
        .line(f"@{{{EVENT_LABEL}}}")
        .line("^x, $^group"),
    )
    + geom_text(aes(x=EVENT_DATE, y=FLAG_Y, label=EVENT_LABEL), data=events_df, vjust=-1.5, size=4, color=INK)
    + geom_point(aes(x=EVENT_DATE, y=CLOSE), data=events_df, color=INK_MUTED, size=2.5, tooltips="none")
    + scale_color_manual(values=EVENT_COLORS, name=EVENT_TYPE)
    + scale_shape_manual(values=EVENT_SHAPES, name=EVENT_TYPE)
    + scale_x_datetime(breaks=list(month_starts), format="%b %Y")
    + scale_y_continuous(limits=[y_min, y_max])
    + labs(x=DATE, y=CLOSE, title=title)
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
