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

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
AMBER = "#DDCC77"  # semantic anchor for the campaign-launch event marker

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
CHANNELS = ["Organic Search", "Direct", "Social Media", "Referral"]  # role: y
VISITS = "Website Visits (Thousands)"  # role: extra
CHANNEL = "Acquisition Channel"  # role: category

# Data: monthly website visits by acquisition channel, Jan 2023 - Aug 2024
# Replace this block with your own table, for example df = pd.read_csv("visits.csv")
np.random.seed(42)
n_months = 20
months = pd.date_range("2023-01", periods=n_months, freq="MS")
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

df = pd.DataFrame(
    {MONTH: months, CHANNELS[0]: organic, CHANNELS[1]: direct, CHANNELS[2]: social, CHANNELS[3]: referral}
)

# Plot
# Long format for the stack, largest channel (by total visits) at the bottom
channel_order = df[CHANNELS].sum().sort_values(ascending=False).index.tolist()
long_df = df.melt(id_vars=MONTH, value_vars=CHANNELS, var_name=CHANNEL, value_name=VISITS)
long_df[CHANNEL] = pd.Categorical(long_df[CHANNEL], categories=channel_order, ordered=True)
long_df["MonthNum"] = long_df[MONTH].rank(method="dense").astype(int) - 1  # month index along the axis
last_month = long_df["MonthNum"].max()

# Story: the month before the fastest-growing channel's gain first jumps well above its usual month-to-month change
growth_channel = df[CHANNELS].iloc[-1].sub(df[CHANNELS].iloc[0]).idxmax()
channel_gain = df[growth_channel].diff().to_numpy()[1:]
takeoff = int(np.argmax(channel_gain > 3 * np.median(np.abs(channel_gain)))) + 1
launch = takeoff - 1
total = df[CHANNELS].sum(axis=1)
callout_y = total.iloc[launch] + 0.1 * total.max()

# Axis ticks: the first month and every sixth month after it
tick_nums = list(range(0, last_month + 1, 6))
tick_labels = [df[MONTH].iloc[k].strftime("%b %Y") for k in tick_nums]

# Richer tooltip: channel title plus visits (lets-plot-distinctive interactive feature)
area_tooltips = layer_tooltips().title(f"@{{{CHANNEL}}}").line(f"Visits|@{{{VISITS}}} k")

# Create stacked area chart
plot = (
    ggplot(long_df, aes(x="MonthNum", y=VISITS, fill=CHANNEL))
    + geom_area(alpha=0.85, position="stack", size=0.5, color=PAGE_BG, tooltips=area_tooltips)
    + geom_vline(xintercept=launch, linetype="dashed", color=AMBER, size=0.8, alpha=0.9)
    + geom_text(x=launch, y=callout_y, label="Paid social campaign launch", size=4.1, color=INK, hjust=0, nudge_x=0.4)
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(name=MONTH, breaks=tick_nums, labels=tick_labels)
    + scale_y_continuous(name=VISITS, format=",d")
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

# Save as PNG (scale 4x for 3200x1800 px)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)

# Save interactive HTML version
ggsave(plot, f"plot-{THEME}.html", path=".")
