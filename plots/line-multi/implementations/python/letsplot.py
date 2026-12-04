"""anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
MONTH_LABEL = "Month name"  # role: extra
SALES = "Sales (thousands USD)"  # role: y
PRODUCT_LINE = "Product Line"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
months = np.arange(1, 13)
month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Realistic sales trajectories with distinct shapes
electronics = 150 + np.cumsum(np.random.randn(12) * 8) + np.linspace(0, 40, 12)
clothing = 120 + np.cumsum(np.random.randn(12) * 6) + np.sin(np.linspace(0, 2 * np.pi, 12)) * 20
home_goods = 90 + np.cumsum(np.random.randn(12) * 5) + np.linspace(0, 25, 12)

df = pd.DataFrame(
    {
        MONTH: np.tile(months, 3),
        MONTH_LABEL: np.tile(month_labels, 3),
        SALES: np.concatenate([electronics, clothing, home_goods]),
        PRODUCT_LINE: np.repeat(["Electronics", "Clothing", "Home Goods"], 12),
    }
)

# Plot
# The first series (top performer) is drawn with stronger visual weight, the others recede
series = list(df[PRODUCT_LINE].unique())
lead_df = df[df[PRODUCT_LINE] == series[0]]
other_df = df[df[PRODUCT_LINE] != series[0]]
LEAD_SIZE, LEAD_POINT, OTHER_SIZE, OTHER_POINT, OTHER_ALPHA = 2.2, 4.5, 0.9, 2.5, 0.55

# Distinctive lets-plot feature: interactive per-point tooltips (custom formatting,
# not just a ggplot2 port) surfaced in the saved HTML.
line_tooltips = (
    layer_tooltips().line("^color").line(f"@{{{MONTH_LABEL}}}|@{{{SALES}}}").format(f"@{{{SALES}}}", "{,.0f}k USD")
)

month_axis = df.drop_duplicates(MONTH).sort_values(MONTH)

plot = (
    ggplot(df, aes(x=MONTH, y=SALES, color=PRODUCT_LINE))
    + geom_line(data=other_df, size=OTHER_SIZE, alpha=OTHER_ALPHA, tooltips=line_tooltips)
    + geom_point(data=other_df, size=OTHER_POINT, alpha=OTHER_ALPHA, tooltips=line_tooltips)
    + geom_line(data=lead_df, size=LEAD_SIZE, alpha=1.0, tooltips=line_tooltips)
    + geom_point(data=lead_df, size=LEAD_POINT, alpha=1.0, tooltips=line_tooltips)
    + scale_color_manual(values=IMPRINT_PALETTE, breaks=series)
    + scale_x_continuous(breaks=month_axis[MONTH].tolist(), labels=month_axis[MONTH_LABEL].tolist())
    # Legend swatches carry the same alpha and weight as the marks they explain
    + guides(
        color=guide_legend(
            override_aes={
                "alpha": [1.0] + [OTHER_ALPHA] * (len(series) - 1),
                "size": [LEAD_SIZE] + [OTHER_SIZE] * (len(series) - 1),
            }
        )
    )
    + labs(title="line-multi · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK, face="plain"),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_title=element_text(size=16, color=INK, face="plain"),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
    )
    + ggsize(800, 450)
)

# Save PNG (scale 4x for canonical 3200 x 1800 px) and HTML (custom tooltips)
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
