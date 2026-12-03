""" anyplot.ai
bar-stacked: Stacked Bar Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os

import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
QUARTER = "Quarter"  # role: category
PRODUCT = "Product"  # role: component
SALES = "Sales (Thousands $)"  # role: value

# Data: quarterly sales by product category
df = pd.DataFrame(
    {
        QUARTER: ["Q1", "Q2", "Q3", "Q4"] * 4,
        PRODUCT: ["Electronics"] * 4 + ["Furniture"] * 4 + ["Clothing"] * 4 + ["Office Supplies"] * 4,
        SALES: [120, 145, 165, 190, 85, 92, 78, 110, 65, 88, 95, 72, 45, 52, 48, 58],
    }
)

# Plot
plot = (
    ggplot(df, aes(x=QUARTER, y=SALES, fill=PRODUCT))
    + geom_bar(
        stat="identity",
        position="stack",
        width=0.65,
        color=PAGE_BG,
        size=0.3,
        tooltips=layer_tooltips().title(f"@{PRODUCT}").line("Sales: @{" + SALES + "} K$"),
    )
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_y_continuous(limits=[0, df.groupby(QUARTER)[SALES].sum().max() * 1.08], expand=[0, 0])
    + labs(title="bar-stacked · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_ticks=element_blank(),
        axis_line_y=element_line(color=INK_SOFT, size=0.3),
        axis_line_x=element_line(color=INK_SOFT, size=0.3),
        plot_title=element_text(size=16, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_position="right",
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
