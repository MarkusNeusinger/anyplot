""" anyplot.ai
area-stacked: Stacked Area Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from mizani.formatters import comma_format
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_line,
    geom_text,
    ggplot,
    labs,
    position_stack,
    scale_fill_manual,
    scale_x_date,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SERIES = ["Organic Search", "Direct", "Referral", "Social Media"]  # role: y
SOURCE = "Traffic Source"  # role: category
VISITORS = "Monthly Visitors (thousands)"  # role: extra

# Data: website traffic sources over 24 months, in thousands of visitors.
# Replace this block with your own table, for example df = pd.read_csv("traffic.csv")
np.random.seed(42)
dates = pd.date_range(start="2023-01-01", periods=24, freq="MS")
base_direct = 15000 + np.cumsum(np.random.randn(24) * 500)
base_organic = 25000 + np.cumsum(np.random.randn(24) * 800) + np.arange(24) * 300
base_referral = 10000 + np.cumsum(np.random.randn(24) * 400)
base_social = 8000 + np.cumsum(np.random.randn(24) * 600) + np.arange(24) * 200
direct = np.maximum(base_direct, 5000) / 1000
organic = np.maximum(base_organic, 10000) / 1000
referral = np.maximum(base_referral, 3000) / 1000
social = np.maximum(base_social, 2000) / 1000
df = pd.DataFrame({MONTH: dates, SERIES[0]: organic, SERIES[1]: direct, SERIES[2]: referral, SERIES[3]: social})

# Plot: reads only df and the constants above
# Long format; largest series (by mean) first, so it sits at the bottom of the stack
long = df.melt(id_vars=MONTH, value_vars=SERIES, var_name=SOURCE, value_name=VISITORS)
source_order = long.groupby(SOURCE, sort=False)[VISITORS].mean().sort_values(ascending=False).index.tolist()
long[SOURCE] = pd.Categorical(long[SOURCE], categories=source_order, ordered=True)

# Running total across sources, overlaid as a dashed line with a label at its last point
totals = long.groupby(MONTH, observed=True)[VISITORS].sum().reset_index()
last_total = totals.iloc[[-1]].copy()
last_total["label"] = "Total"

# Style
anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major_x=element_blank(),
    panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
    panel_grid_minor=element_blank(),
    plot_title=element_text(size=12, weight="bold", color=INK),
    axis_title=element_text(size=10, color=INK),
    axis_text=element_text(size=8, color=INK_SOFT),
    axis_text_x=element_text(angle=45, hjust=1, margin={"t": 6, "unit": "pt"}),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(size=8, color=INK_SOFT),
    legend_title=element_text(size=9, color=INK),
)

# Create stacked area chart: a subtle ink outline on each band's upper edge
# (outline_type) plus a dashed total-traffic overlay for the cumulative read.
# position_stack(reverse=True) puts the first factor level (Organic Search,
# the largest series) at the bottom of the stack, matching source_order and
# the spec's "largest at bottom" size ordering.
plot = (
    ggplot(long, aes(x=MONTH, y=VISITORS, fill=SOURCE))
    + geom_area(alpha=0.85, outline_type="upper", color=INK_SOFT, size=0.35, position=position_stack(reverse=True))
    + geom_line(totals, aes(x=MONTH, y=VISITORS), color=INK, linetype="dashed", size=0.8, alpha=0.8, inherit_aes=False)
    + geom_text(
        last_total, aes(x=MONTH, y=VISITORS, label="label"), color=INK, size=9, ha="left", nudge_x=10, inherit_aes=False
    )
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=source_order)
    + scale_x_date(date_labels="%b %Y", date_breaks="3 months", expand=(0.02, 12, 0.02, 40))
    + scale_y_continuous(labels=comma_format(), expand=(0, 0, 0.08, 0))
    + labs(title="area-stacked · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
