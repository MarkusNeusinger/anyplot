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

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SALES = ["Sales (thousands USD)"]  # role: y
PRODUCT_LINE = "Product Line"  # role: series
MONTH_LABEL = "Month label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
months = np.arange(1, 13)
month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
electronics = 150 + np.cumsum(np.random.randn(12) * 8) + np.linspace(0, 40, 12)
clothing = 120 + np.cumsum(np.random.randn(12) * 6) + np.sin(np.linspace(0, 2 * np.pi, 12)) * 20
home_goods = 90 + np.cumsum(np.random.randn(12) * 5) + np.linspace(0, 25, 12)
df = pd.DataFrame(
    {
        MONTH: np.tile(months, 3),
        MONTH_LABEL: np.tile(month_labels, 3),
        SALES[0]: np.concatenate([electronics, clothing, home_goods]),
        PRODUCT_LINE: np.repeat(["Electronics", "Clothing", "Home Goods"], 12),
    }
)

# Plot
# The first series in the data is the top performer: drawn with stronger visual weight
series = list(df[PRODUCT_LINE].unique())
lead_df = df[df[PRODUCT_LINE] == series[0]]
other_df = df[df[PRODUCT_LINE] != series[0]]

month_ticks = df.dropna(subset=[MONTH, MONTH_LABEL]).drop_duplicates(MONTH).sort_values(MONTH)

plot = (
    ggplot(df, aes(x=MONTH, y=SALES[0], color=PRODUCT_LINE))
    + geom_line(data=other_df, size=0.9, alpha=0.55)
    + geom_point(data=other_df, size=2.5, alpha=0.55)
    + geom_line(data=lead_df, size=2.2, alpha=1.0)
    + geom_point(data=lead_df, size=4.5, alpha=1.0)
    + scale_color_manual(values=IMPRINT_PALETTE, breaks=series)
    + scale_x_continuous(breaks=month_ticks[MONTH].tolist(), labels=month_ticks[MONTH_LABEL].tolist())
    + labs(title="line-multi · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK, face="plain"),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK, face="plain"),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
        axis_line=element_line(color=INK_SOFT, size=0.5),
    )
    + ggsize(800, 450)
)

# Save PNG (scale 4x for canonical 3200 x 1800 px) and HTML
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
