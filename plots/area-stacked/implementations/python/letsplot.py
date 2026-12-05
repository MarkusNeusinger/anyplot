""" anyplot.ai
area-stacked: Stacked Area Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-05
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

# Columns
MONTH = "Month"  # role: x
# Channels in stacking order, largest at the bottom
CHANNELS = ["Organic Search", "Direct", "Social Media", "Referral"]  # role: y
CHANNEL = "Acquisition Channel"  # role: category
VISITS = "Website Visits (Thousands)"  # role: extra
MONTH_LABEL = "Month label"  # role: extra

# Data: monthly website visits by acquisition channel, Jan 2023 - Aug 2024
# (replace this block with your own table, for example df = pd.read_csv("visits.csv"))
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

# One column per channel, one row per month
df = pd.DataFrame(dict(zip(CHANNELS, [organic, direct, social, referral], strict=True)))
df[MONTH] = t
df[MONTH_LABEL] = months.strftime("%b %Y")

# Plot
# Long format for the stacked layers, channels ordered for stacking
long = df.melt(id_vars=[MONTH, MONTH_LABEL], value_vars=CHANNELS, var_name=CHANNEL, value_name=VISITS)
long[CHANNEL] = pd.Categorical(long[CHANNEL], categories=CHANNELS, ordered=True)

# Annotate the story: the month where growth accelerates most is the campaign launch
acceleration = df[CHANNELS].diff().diff().shift(-1).max(axis=1).fillna(float("-inf"))
launch_month = df.loc[acceleration.idxmax(), MONTH]
callout_y = df.loc[df[MONTH] == launch_month, CHANNELS].sum(axis=1).iloc[0] + 18

# Axis ticks: first month, every sixth month, last month, labelled from the data
last_month = df[MONTH].max()
month_ticks = [m for m in df[MONTH][::6] if last_month - m >= 3] + [last_month]
tick_labels = [df.loc[df[MONTH] == m, MONTH_LABEL].iloc[0] for m in month_ticks]

# Richer tooltip: bolded channel title plus the visit count (lets-plot-distinctive interactive feature)
area_tooltips = layer_tooltips().title(f"@{{{CHANNEL}}}").line(f"Visits|@{{{VISITS}}} k")

# Create stacked area chart
plot = (
    ggplot(long, aes(x=MONTH, y=VISITS, fill=CHANNEL))
    + geom_area(alpha=0.85, position="stack", size=0.5, color=PAGE_BG, tooltips=area_tooltips)
    + geom_vline(xintercept=launch_month, linetype="dashed", color=AMBER, size=0.8, alpha=0.9)
    + geom_text(
        x=launch_month, y=callout_y, label="Paid social campaign launch", size=4.1, color=INK, hjust=0, nudge_x=0.4
    )
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(name=MONTH, breaks=month_ticks, labels=tick_labels)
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
