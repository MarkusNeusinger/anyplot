""" anyplot.ai
candlestick-volume: Stock Candlestick Chart with Volume
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_grid,
    geom_col,
    geom_rect,
    geom_segment,
    ggplot,
    ggsave,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open"  # role: open
HIGH = "High"  # role: high
LOW = "Low"  # role: low
CLOSE = "Close"  # role: close
VOLUME = "Volume"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv", parse_dates=[DATE])
rng = np.random.default_rng(7)
n_periods = 60
target = np.linspace(110, 85, n_periods)  # slow decline the random days wander around
open_prices = np.empty(n_periods)
close_prices = np.empty(n_periods)
previous_close = 109.0
for i in range(n_periods):
    open_prices[i] = previous_close + np.clip(rng.normal(0, 0.25), -0.5, 0.5)
    p_up = np.clip(0.5 + (target[i] - open_prices[i]) * 0.12, 0.15, 0.85)
    direction = 1 if rng.random() < p_up else -1
    close_prices[i] = open_prices[i] + direction * rng.uniform(0.6, 2.0)
    previous_close = close_prices[i]
volumes = rng.uniform(0.2e6, 1.3e6, n_periods)
spikes = rng.choice(n_periods, size=5, replace=False)
volumes[spikes] = rng.uniform(2.85e6, 3.2e6, 5)
df = pd.DataFrame(
    {
        DATE: pd.date_range("2024-01-01", periods=n_periods, freq="D"),
        OPEN: open_prices,
        HIGH: np.maximum(open_prices, close_prices) + rng.uniform(0.2, 0.9, n_periods),
        LOW: np.minimum(open_prices, close_prices) - rng.uniform(0.2, 0.9, n_periods),
        CLOSE: close_prices,
        VOLUME: volumes,
    }
)

# Plot
df["direction"] = np.where(df[CLOSE] >= df[OPEN], "Up", "Down")

# Candle bodies and volume bars fill 0.7 of the spacing between two dates
spacing = df[DATE].diff().median()
half_width = spacing * 0.7 / 2
df["x_min"] = df[DATE] - half_width
df["x_max"] = df[DATE] + half_width

# One copy of the table per facet pane, panes stacked price over volume
PANES = ["Price (USD)", VOLUME]
df_price = df.assign(pane=pd.Categorical([PANES[0]] * len(df), categories=PANES))
df_volume = df.assign(pane=pd.Categorical([PANES[1]] * len(df), categories=PANES))


def axis_labels(values):
    """Short tick labels sized to the magnitude of the panel's own ticks."""
    top = max(abs(v) for v in values)
    if top >= 1e6:
        return [f"{v / 1e6:g}M" if v else "0" for v in values]
    if top >= 1e3:
        return [f"{v / 1e3:g}K" if v else "0" for v in values]
    return [f"{v:g}" for v in values]


direction_colors = {"Up": UP_COLOR, "Down": DOWN_COLOR}

plot = (
    ggplot()
    # Wicks: low to high
    + geom_segment(
        aes(x=DATE, y=LOW, xend=DATE, yend=HIGH, color="direction"), data=df_price, size=0.5, show_legend=False
    )
    # Bodies: open to close
    + geom_rect(
        aes(xmin="x_min", xmax="x_max", ymin=OPEN, ymax=CLOSE, fill="direction"), data=df_price, show_legend=False
    )
    # Volume bars in the same up/down colors
    + geom_col(aes(x=DATE, y=VOLUME, fill="direction"), data=df_volume, width=0.7, show_legend=False)
    + facet_grid("pane ~ .", scales="free_y", space={"x": [1], "y": [71, 29]})
    + scale_y_continuous(labels=axis_labels)
    + scale_color_manual(values=direction_colors)
    + scale_fill_manual(values=direction_colors)
    + labs(title="Daily OHLC and Volume · candlestick-volume · python · plotnine · anyplot.ai", x=DATE, y="")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_rect(color=INK_SOFT, fill=None, size=0.3),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        strip_text_y=element_text(size=9, color=INK),
        panel_grid_major_y=element_line(color=INK_SOFT, size=0.2, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
    )
)

ggsave(plot, f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
