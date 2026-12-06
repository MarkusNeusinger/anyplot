""" anyplot.ai
timeseries-decomposition: Time Series Decomposition Plot
Library: letsplot 4.9.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-14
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
    geom_line,
    geom_point,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_x_datetime,
    scale_y_continuous,
    theme,
)
from statsmodels.tsa.seasonal import seasonal_decompose


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: one position per component, in panel order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
COMPONENTS = ["Original", "Trend", "Seasonal", "Residual"]  # the panels, top to bottom
# Observations per seasonal cycle, looked up by the spacing of the dates: hourly data cycles daily,
# daily data weekly, weekly and monthly data yearly, quarterly data yearly
CYCLE_BY_SPACING = {
    pd.Timedelta(hours=1): 24,
    pd.Timedelta(days=1): 7,
    pd.Timedelta(weeks=1): 52,
    pd.Timedelta(days=30.44): 12,
    pd.Timedelta(days=91.31): 4,
}


def round_breaks(low, high, count=5):
    """About count round values from low to high, at a step of 1, 2, 2.5 or 5 times a power of ten."""
    if not high > low:
        return [low]
    power = 10.0 ** np.floor(np.log10((high - low) / count))
    step = power * next(m for m in (1, 2, 2.5, 5, 10) if m * power >= (high - low) / count)
    return list(np.arange(np.ceil(low / step), np.floor(high / step) + 1) * step)


# Columns: set these to your table's column names
MONTH = "Month"  # role: date
PASSENGERS = "Passengers (thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("passengers.csv")
np.random.seed(42)
months = pd.date_range("2015-01-01", periods=120, freq="MS")
growth = 2400 * 1.04 ** (np.arange(months.size) / 12)  # about 4 % more travellers each year
season = 330 * np.cos(2 * np.pi * (months.month - 7.5) / 12) + 70 * np.cos(4 * np.pi * (months.month - 0.5) / 12)
df = pd.DataFrame({MONTH: months, PASSENGERS: (growth + season + np.random.normal(0, 40, months.size)).round(1)})

# Plot: reads only df and the constants above
series = df.dropna(subset=[MONTH]).set_index(MONTH)[PASSENGERS].astype(float)
series.index = pd.to_datetime(series.index)
series = series.sort_index()
spacing = series.index.to_series().diff().median()
period = CYCLE_BY_SPACING[min(CYCLE_BY_SPACING, key=lambda step: abs(np.log(spacing / step)))]
observed = series.notna()

# The decomposition needs two full cycles and no gaps: a missing value is filled over time for the
# fit only, so the original line keeps its gap and the residual stays empty there.
decomposed = observed.sum() >= 2 * period
if decomposed:
    fit = seasonal_decompose(series.interpolate(method="time", limit_direction="both"), period=period)
    parts = [series, fit.trend, fit.seasonal, fit.resid.where(observed)]
    subtitle = f"Additive decomposition over a cycle of {period} observations"
else:
    parts = [series] + [series * np.nan] * 3
    subtitle = f"Trend, seasonal and residual need two full cycles ({2 * period} observations); this series has {observed.sum()}"

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.4),
    panel_grid_minor=element_blank(),
    axis_line_x=element_line(color=INK_SOFT, size=0.5),
    axis_ticks_x=element_line(color=INK_SOFT),
    axis_ticks_y=element_blank(),
    axis_title_x=element_text(color=INK, size=12),
    axis_title_y=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=10),
    plot_title=element_text(color=INK, size=11, face="bold"),
)

# One panel per component on the same date range, each with its own y scale and round breaks inside it;
# date labels as coarse as the span allows, so no two read the same
span = series.index.max() - series.index.min()
date_format = "%Y" if span >= pd.Timedelta(days=3 * 365) else "%b %Y" if span >= pd.Timedelta(days=60) else "%d %b"
y_title = PASSENGERS.replace(" (", "\n(", 1)  # the unit on a line of its own fits a short panel
panels = []
for i, (name, part) in enumerate(zip(COMPONENTS, parts, strict=True)):
    frame = pd.DataFrame({MONTH: series.index, PASSENGERS: part.to_numpy()})
    color = IMPRINT_PALETTE[i]
    mark = geom_point(size=1.6, color=color) if name == COMPONENTS[-1] else geom_line(size=1.1, color=color)
    breaks = round_breaks(part.min(), part.max()) if part.notna().any() else []
    panel = (
        ggplot(frame, aes(x=MONTH, y=PASSENGERS))
        + mark
        + scale_x_datetime(limits=[series.index.min(), series.index.max()], format=date_format)
        + scale_y_continuous(breaks=breaks, format=",~g")
        + labs(title=name, y=y_title)
        + anyplot_theme
    )
    if name != COMPONENTS[-1]:
        panel += theme(axis_text_x=element_blank(), axis_title_x=element_blank(), axis_ticks_x=element_blank())
    panels.append(panel)

plot = (
    gggrid(panels, ncol=1, align=True, heights=[1, 1, 1, 1.25])
    + labs(title="timeseries-decomposition · python · letsplot · anyplot.ai", subtitle=subtitle)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=16),
        plot_subtitle=element_text(color=INK_SOFT, size=10),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
