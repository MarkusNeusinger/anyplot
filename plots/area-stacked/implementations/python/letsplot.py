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

# Constants
CAMPAIGN_START = 13  # month index of the paid social campaign launch
TICK_STEP = 6  # months between labelled ticks

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
VISITS = ["Website Visits (Thousands)"]  # role: y
CHANNEL = "Acquisition Channel"  # role: category
MONTH_LABEL = "Month label"  # role: extra

# Data: monthly website visits by acquisition channel, Jan 2023 - Aug 2024
# Replace this block with your own table, for example df = pd.read_csv("visits.csv")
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
social_pre = 18 + 0.4 * t
social_post = 18 + 0.4 * 13 + (t - 13) * 4.5
social = np.where(t < 13, social_pre, social_post) + np.cumsum(np.random.randn(n_months) * 1.5)
social = np.maximum(social, 12)

# Referral: small, flat channel
referral = 14 + np.cumsum(np.random.randn(n_months) * 0.8)
referral = np.maximum(referral, 6)

# Long format, largest channel first (stacking order)
channels = ["Organic Search", "Direct", "Social Media", "Referral"]
df = pd.DataFrame(
    {
        MONTH: np.tile(t, 4),
        VISITS[0]: np.concatenate([organic, direct, social, referral]),
        CHANNEL: pd.Categorical(np.repeat(channels, n_months), categories=channels, ordered=True),
        MONTH_LABEL: np.tile(months.strftime("%b %Y"), 4),
    }
)

# Plot
# Annotate the story: where the paid social campaign kicks off growth
y_col = VISITS[0]
stack_top_at_launch = df.loc[df[MONTH] == CAMPAIGN_START, y_col].sum()
callout_y = stack_top_at_launch + 18

# X ticks: every TICK_STEP months plus the last month, labelled from the data
months_axis = df.drop_duplicates(MONTH).sort_values(MONTH)
tick_rows = months_axis.iloc[::TICK_STEP]
if tick_rows.index[-1] != months_axis.index[-1]:
    tick_rows = pd.concat([tick_rows, months_axis.iloc[[-1]]])
tick_months = tick_rows[MONTH].tolist()
tick_labels = tick_rows[MONTH_LABEL].tolist()

# Richer tooltip: bolded channel title plus formatted visits (lets-plot-distinctive
# interactive feature, beyond a generic ggplot2-style port)
area_tooltips = layer_tooltips().title(f"@{{{CHANNEL}}}").line(f"Visits|@{{{y_col}}} k")

# Create stacked area chart
plot = (
    ggplot(df, aes(x=MONTH, y=y_col, fill=CHANNEL))
    + geom_area(alpha=0.85, position="stack", size=0.5, color=PAGE_BG, tooltips=area_tooltips)
    + geom_vline(xintercept=CAMPAIGN_START, linetype="dashed", color=AMBER, size=0.8, alpha=0.9)
    + geom_text(
        x=CAMPAIGN_START, y=callout_y, label="Paid social campaign launch", size=4.1, color=INK, hjust=0, nudge_x=0.4
    )
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(name=MONTH, breaks=tick_months, labels=tick_labels)
    + scale_y_continuous(name=y_col, format=",d")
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
