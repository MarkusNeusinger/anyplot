"""anyplot.ai
bar-grouped: Grouped Bar Chart
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: category
PRODUCT = "Product Category"  # role: group
REVENUE = "Revenue ($ thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        QUARTER: ["Q1", "Q2", "Q3", "Q4"] * 3,
        PRODUCT: ["Electronics"] * 4 + ["Clothing"] * 4 + ["Home & Garden"] * 4,
        REVENUE: [145, 168, 192, 235, 98, 112, 87, 142, 67, 95, 108, 72],
    }
)

# Plot: reads only df and the constants above
plot_df = df.assign(label=df[REVENUE].map(lambda v: f"${v:g}K"))

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major_y=element_line(color=GRID, size=0.3),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(size=16, color=INK, face="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_title=element_text(size=11, color=INK),
    legend_position="right",
)

# Native lets-plot tooltips: each bar reports its group, category and formatted value
tooltips = layer_tooltips().line(f"@{{{PRODUCT}}}").line(f"{QUARTER}|@{{{QUARTER}}}").line(f"{REVENUE}|@{{{REVENUE}}}")

plot = (
    ggplot(plot_df, aes(x=QUARTER, y=REVENUE, fill=PRODUCT))
    + geom_bar(
        stat="identity", position=position_dodge(width=0.8), width=0.75, color=PAGE_BG, size=0.4, tooltips=tooltips
    )
    + geom_text(
        aes(label="label", group=PRODUCT),
        position=position_dodge(width=0.8),
        vjust=-0.5,
        size=3.8,
        color=INK_SOFT,
        tooltips="none",
    )
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_y_continuous(format="${.0f}K", expand=[0, 0], limits=[0, df[REVENUE].max() * 1.12])
    + labs(title="bar-grouped · python · letsplot · anyplot.ai")
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
