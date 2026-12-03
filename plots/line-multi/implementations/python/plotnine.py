"""anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import calendar
import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_discrete,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, brand green first
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SALES = "Sales (thousands USD)"  # role: extra
SALES_COLUMNS = ["Sales (thousands USD)"]  # role: y
PRODUCT = "Product Line"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
# Monthly sales for 4 product lines over 12 months, listed in year-end ranking
# order so the legend reads top-to-bottom like the lines
np.random.seed(42)
months = np.arange(1, 13)

electronics = 100 + months * 9 + np.cumsum(np.random.normal(0, 3, 12)) * 0.4
accessories = 85 + months * 3.2 + np.cumsum(np.random.normal(0, 2.5, 12)) * 0.4
furniture = 95 + np.sin(months * 0.4) * 6 + np.cumsum(np.random.normal(0, 2, 12)) * 0.3
clothing = 128 - months * 3.8 + np.cumsum(np.random.normal(0, 2.5, 12)) * 0.4

df = pd.DataFrame(
    {
        MONTH: np.tile([calendar.month_abbr[m] for m in months], 4),
        SALES: np.concatenate([electronics, accessories, furniture, clothing]),
        PRODUCT: np.repeat(["Electronics", "Accessories", "Furniture", "Clothing"], 12),
    }
)

# Plot
groups = df[PRODUCT].unique().tolist()
x_order = df[MONTH].unique().tolist()
brand_only = df[df[PRODUCT] == groups[0]]

# Direct end-of-line value labels (last x) so the crossover story reads
# without relying on the legend alone. Labels are spread apart with a minimum
# gap so close year-end values don't collide.
LABEL = "label"
LABEL_Y = "label_y"
end_labels = (
    df.loc[df[MONTH] == x_order[-1], [PRODUCT, MONTH, SALES]].sort_values(SALES, ascending=False).reset_index(drop=True)
)
end_labels[LABEL_Y] = end_labels[SALES]
min_gap = (df[SALES].max() - df[SALES].min()) * 0.1
for i in range(1, len(end_labels)):
    if end_labels.loc[i - 1, LABEL_Y] - end_labels.loc[i, LABEL_Y] < min_gap:
        end_labels.loc[i, LABEL_Y] = end_labels.loc[i - 1, LABEL_Y] - min_gap
end_labels[LABEL] = end_labels[SALES].round(0).astype(int).astype(str)

# Base lines for all series, brand series redrawn thicker on top to lead the
# eye, plus direct end-of-line value labels
plot = (
    ggplot(df, aes(x=MONTH, y=SALES, color=PRODUCT, group=PRODUCT))
    + geom_line(size=1.3)
    + geom_point(aes(fill=PRODUCT), shape="o", color=PAGE_BG, stroke=0.6, size=2.9)
    + geom_line(data=brand_only, size=2.1, show_legend=False)
    + geom_text(
        data=end_labels,
        mapping=aes(x=MONTH, y=LABEL_Y, label=LABEL, color=PRODUCT),
        ha="left",
        nudge_x=0.35,
        size=5.5,
        fontweight="bold",
        show_legend=False,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=groups, guide=None)
    + scale_x_discrete(limits=x_order, expand=(0, 0.6, 0, 1.3))
    + labs(title="line-multi · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
        axis_line=element_blank(),
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK, ha="center"),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        legend_key=element_rect(fill=PAGE_BG, color=None),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_position="right",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
