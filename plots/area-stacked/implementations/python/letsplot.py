"""anyplot.ai
area-stacked: Stacked Area Chart
Library: letsplot 4.11.0 | Python 3.13.15
Quality: pending | Updated: 2026-08-17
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
    geom_text,
    geom_vline,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per series in order (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
AMBER = "#DDCC77"  # semantic anchor for the campaign-launch event marker

# Constants
TREND_WINDOW = 3  # months averaged on each side when looking for the growth break

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
VISITS = ["Website Visits (Thousands)"]  # role: y
CHANNEL = "Acquisition Channel"  # role: category
MONTH_NO = "Month number"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("visits.csv")
# Monthly website visits by acquisition channel, Jan 2023 - Aug 2024
np.random.seed(42)
n_months = 20
months = pd.date_range("2023-01", periods=n_months, freq="ME")
t = np.arange(n_months)

# Organic search: steady, largest channel with mild seasonality
organic = 95 + 8 * np.sin(np.linspace(0, 3 * np.pi, n_months)) + np.cumsum(np.random.randn(n_months) * 2)
organic = np.maximum(organic, 60)

# Direct: stable, slowly tapering as other channels grow
direct = 55 - 0.4 * t + np.cumsum(np.random.randn(n_months) * 1.2)
direct = np.maximum(direct, 30)

# Social media: a paid campaign launches at month 13, sharply accelerating growth
campaign_start = 13
social_pre = 18 + 0.4 * t
social_post = 18 + 0.4 * campaign_start + (t - campaign_start) * 4.5
social = np.where(t < campaign_start, social_pre, social_post) + np.cumsum(np.random.randn(n_months) * 1.5)
social = np.maximum(social, 12)

# Referral: small, flat channel
referral = 14 + np.cumsum(np.random.randn(n_months) * 0.8)
referral = np.maximum(referral, 6)

# Long format, channels in stacking order (largest at the bottom)
channel_names = ["Organic Search", "Direct", "Social Media", "Referral"]
df = pd.DataFrame(
    {
        MONTH: np.tile(months, len(channel_names)),
        VISITS[0]: np.concatenate([organic, direct, social, referral]),
        CHANNEL: np.repeat(channel_names, n_months),
    }
)

# Plot: reads only df and the constants above
value = VISITS[0]
channel_order = df[CHANNEL].dropna().unique()
df[CHANNEL] = pd.Categorical(df[CHANNEL], categories=channel_order, ordered=True)
month_dates = np.sort(df[MONTH].unique())
df[MONTH_NO] = np.searchsorted(month_dates, df[MONTH].to_numpy())
n_plot_months = len(month_dates)

# Axis ticks: every sixth month plus the last one
tick_months = [*range(0, n_plot_months - 3, 6), n_plot_months - 1]
tick_labels = [pd.Timestamp(month_dates[i]).strftime("%b %Y") for i in tick_months]

# Annotate the story: the month where one channel's growth breaks upward most sharply (largest
# rise in its average monthly gain), drawn only when the series is long enough to tell
gains = df.pivot_table(index=MONTH_NO, columns=CHANNEL, values=value, observed=True).diff().iloc[1:]
w = TREND_WINDOW
shifts = pd.DataFrame(
    {
        channel: [
            gains[channel].iloc[i : i + w].mean() - gains[channel].iloc[max(0, i - w) : i].mean()
            for i in range(1, len(gains) - w + 1)
        ]
        for channel in gains.columns
    },
    index=range(1, len(gains) - w + 1),
)
totals = df.groupby(MONTH_NO, observed=True)[value].sum()

# Richer tooltip: bolded channel title plus the visits (lets-plot-distinctive
# interactive feature, beyond a generic ggplot2-style port)
area_tooltips = layer_tooltips().title(f"@{{{CHANNEL}}}").line(f"Visits|@{{{value}}} k")

# Create stacked area chart
plot = (
    ggplot(df, aes(x=MONTH_NO, y=value, fill=CHANNEL))
    + geom_area(alpha=0.85, position="stack", size=0.5, color=PAGE_BG, tooltips=area_tooltips)
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(name=MONTH, breaks=tick_months, labels=tick_labels)
    + scale_y_continuous(name=value, format=",d")
    + labs(title="area-stacked · python · letsplot · anyplot.ai", fill=CHANNEL)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=RULE, size=0.5),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line_x=element_line(color=INK_SOFT),
        axis_line_y=element_line(color=INK_SOFT),
        legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="right",
    )
    + ggsize(800, 450)
)

# The launch marker needs enough months on both sides of the break to be told
if not shifts.empty:
    launch_month = int(shifts.max(axis=1).idxmax())
    callout_y = totals.loc[launch_month] + 0.09 * totals.max()
    plot = (
        plot
        + geom_vline(xintercept=launch_month, linetype="dashed", color=AMBER, size=0.8, alpha=0.9)
        + geom_text(
            x=launch_month, y=callout_y, label="Paid social campaign launch", size=4.1, color=INK, hjust=0, nudge_x=0.4
        )
    )

# Save as PNG (scale 4x for 3200x1800 px)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)

# Save interactive HTML version
ggsave(plot, f"plot-{THEME}.html", path=".")
