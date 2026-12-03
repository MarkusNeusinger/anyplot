""" anyplot.ai
indicator-bollinger: Bollinger Bands Indicator Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_ribbon,
    ggplot,
    ggsize,
    labs,
    scale_color_manual,
    scale_linetype_manual,
    scale_size_manual,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# element_line has no alpha argument; lets-plot reads the alpha from an rgba() color
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: price in position 1, the shared band color in position 3
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
BAND_COLOR = IMPRINT_PALETTE[2]

# Constants
WINDOW = 20  # standard 20-period moving average
NUM_STD = 2  # standard band width of 2 standard deviations

# Columns: set these to your table's column names
DATE = "Date"  # role: date
CLOSE = "Close price"  # role: close
SMA = "20-day SMA"  # role: sma
UPPER = "Upper band (+2σ)"  # role: upper_band
LOWER = "Lower band (−2σ)"  # role: lower_band

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
np.random.seed(42)
n_periods = 120
dates = pd.date_range(start="2024-01-01", periods=n_periods, freq="B")
returns = np.random.normal(0.0005, 0.018, n_periods)
# Volatility clustering in the middle of the series
volatility_multiplier = np.where((np.arange(n_periods) > 40) & (np.arange(n_periods) < 70), 1.8, 1.0)
returns = returns * volatility_multiplier
close = 100 * np.exp(np.cumsum(returns))
close_series = pd.Series(close)
sma = close_series.rolling(window=WINDOW).mean()
std = close_series.rolling(window=WINDOW).std()
df = pd.DataFrame(
    {
        DATE: dates,
        CLOSE: close,
        SMA: sma.values,
        UPPER: (sma + NUM_STD * std).values,
        LOWER: (sma - NUM_STD * std).values,
    }
)

# Plot
SERIES = [CLOSE, SMA, UPPER, LOWER]
long_df = df.melt(id_vars=DATE, value_vars=SERIES, var_name="Series", value_name="Price (USD)")
long_df["Series"] = pd.Categorical(long_df["Series"], categories=SERIES)

plot = (
    ggplot()
    + geom_ribbon(aes(x=DATE, ymin=LOWER, ymax=UPPER), data=df, fill=BAND_COLOR, alpha=0.18)
    + geom_line(aes(x=DATE, y="Price (USD)", color="Series", linetype="Series", size="Series"), data=long_df)
    + scale_color_manual(values=[BRAND, BAND_COLOR, BAND_COLOR, BAND_COLOR])
    + scale_linetype_manual(values=["solid", "dashed", "solid", "solid"])
    + scale_size_manual(values=[1.6, 1.1, 0.8, 0.8])
    + labs(
        title="indicator-bollinger · python · letsplot · anyplot.ai",
        x=DATE,
        y="Price (USD)",
        color="",
        linetype="",
        size="",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_x=element_line(color=PAGE_BG, size=0),
        panel_grid_minor=element_line(color=PAGE_BG, size=0),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_title=element_text(size=16, color=INK),
        legend_position="bottom",
        legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_text=element_text(size=10, color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
