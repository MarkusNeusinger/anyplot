""" anyplot.ai
heatmap-correlation: Correlation Matrix Heatmap
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_fill_gradient2,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MIDPOINT = PAGE_BG  # imprint_div midpoint is theme-adaptive
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
VARIABLES = [
    "Revenue",
    "Marketing",
    "Employees",
    "Satisfaction",
    "Profit",
    "Market Share",
    "Innovation",
    "Debt Ratio",
]  # role: variable_
AXIS_LABEL = "Financial Metric"  # role: extra
CORRELATION = "Correlation"  # role: extra

# Data: replace this block with your own observations, one column per variable, for example df = pd.read_csv("metrics.csv")
np.random.seed(42)
n = 200

revenue = np.random.normal(100, 20, n)
marketing_spend = 0.3 * revenue + np.random.normal(10, 5, n)
employees = 0.5 * revenue + np.random.normal(20, 10, n)
customer_satisfaction = 0.4 * employees - 0.1 * marketing_spend + np.random.normal(50, 15, n)
profit = 0.7 * revenue - 0.5 * marketing_spend + np.random.normal(20, 10, n)
market_share = 0.3 * revenue + 0.2 * customer_satisfaction + np.random.normal(15, 5, n)
innovation_index = np.random.normal(60, 20, n)  # Independent variable
debt_ratio = -0.4 * profit + np.random.normal(30, 10, n)

df = pd.DataFrame(
    dict(
        zip(
            VARIABLES,
            [
                revenue,
                marketing_spend,
                employees,
                customer_satisfaction,
                profit,
                market_share,
                innovation_index,
                debt_ratio,
            ],
            strict=True,
        )
    )
)

# Plot
variables = list(df.columns)
corr = df.corr()

# Long format for geom_tile, lower triangle + diagonal only (the matrix is symmetric)
long_df = corr.stack().rename(CORRELATION).reset_index()
long_df.columns = [AXIS_LABEL + " (y)", AXIS_LABEL + " (x)", CORRELATION]
Y_COL, X_COL = long_df.columns[0], long_df.columns[1]
pos = {v: i for i, v in enumerate(variables)}
long_df = long_df[[pos[x] <= pos[y] for x, y in zip(long_df[X_COL], long_df[Y_COL], strict=True)]].copy()
long_df["label"] = long_df[CORRELATION].round(2).map(lambda v: f"{v:.2f}")
# Annotation color switches with cell darkness: white on saturated cells, ink near the midpoint
# On the light page the mid-blue cells are too pale for white, so the switch sits higher there
TEXT_SWITCH = 0.7 if THEME == "light" else 0.5
long_df["text_color"] = np.where(long_df[CORRELATION].abs() > TEXT_SWITCH, "#FFFFFF", INK)
long_df[X_COL] = pd.Categorical(long_df[X_COL], categories=variables, ordered=True)
long_df[Y_COL] = pd.Categorical(long_df[Y_COL], categories=variables[::-1], ordered=True)

# Title — mandated format, scaled per prompts/plot-generator.md
title = "heatmap-correlation · python · letsplot · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title)))

# Square canvas for a symmetric matrix (600x600 @ scale=4 -> 2400x2400)
plot = (
    ggplot(long_df, aes(x=X_COL, y=Y_COL, fill=CORRELATION))
    + geom_tile(
        color=PAGE_BG,
        size=1.5,
        tooltips=layer_tooltips().line(f"{CORRELATION}|@label").line(f"Row|@{{{Y_COL}}}").line(f"Column|@{{{X_COL}}}"),
    )
    + geom_text(aes(label="label", color="text_color"), size=4.5, fontface="bold", tooltips="none")
    + scale_color_identity()
    + scale_fill_gradient2(
        low="#AE3030",  # Imprint diverging — negative correlation
        mid=MIDPOINT,  # theme-adaptive midpoint
        high="#4467A3",  # Imprint diverging — positive correlation
        midpoint=0,
        limits=[-1, 1],
        name=CORRELATION + "    ",  # trailing spaces keep the title clear of the bar
    )
    + coord_fixed()
    + labs(x=AXIS_LABEL, y=AXIS_LABEL, title=title)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(size=title_fontsize, face="bold", color=INK, hjust=0.5),
        plot_title_position="plot",
        axis_title=element_text(size=12, color=INK),
        axis_title_x=element_text(size=12, color=INK, margin=[14, 0, 0, 0]),
        legend_box_spacing=30,
        legend_margin=[8, 14, 8, 14],
        legend_position="bottom",
        axis_text_x=element_text(size=10, color=INK_SOFT, angle=45, hjust=1),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
    )
    + ggsize(600, 600)
)
# Fixed aspect: a one-panel grid paints the whole canvas with the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save (PNG + interactive HTML)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
