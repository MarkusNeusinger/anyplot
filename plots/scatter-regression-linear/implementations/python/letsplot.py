"""anyplot.ai
scatter-regression-linear: Scatter Plot with Linear Regression
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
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
    geom_label,
    geom_point,
    geom_smooth,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # points
SECONDARY = IMPRINT_PALETTE[1]  # regression line + CI band

# Columns
SPEND = "Advertising Spend ($K)"  # role: x
REVENUE = "Sales Revenue ($K)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
n = 100
advertising_spend = np.random.uniform(10, 100, n)
sales_revenue = 2.5 * advertising_spend + 50 + np.random.randn(n) * 25
df = pd.DataFrame({SPEND: advertising_spend, REVENUE: sales_revenue})

# Plot
# Regression statistics (closed-form OLS, so the annotation matches geom_smooth exactly)
x = df[SPEND].to_numpy()
y = df[REVENUE].to_numpy()
slope = np.sum((x - x.mean()) * (y - y.mean())) / np.sum((x - x.mean()) ** 2)
intercept = y.mean() - slope * x.mean()
r_squared = 1 - np.sum((y - (slope * x + intercept)) ** 2) / np.sum((y - y.mean()) ** 2)
annotation_text = f"y = {slope:.2f}x + {intercept:.1f}\nR² = {r_squared:.3f}"

# Annotation card sits in the empty top-left corner, above the cloud
annotation_x = x.min() + 0.055 * (x.max() - x.min())
annotation_y = y.max() - 0.03 * (y.max() - y.min())

plot = (
    ggplot(df, aes(x=SPEND, y=REVENUE))
    + geom_point(
        shape=21,
        fill=BRAND,
        color=PAGE_BG,
        stroke=0.6,
        size=3,
        alpha=0.65,
        tooltips=layer_tooltips().line(f"Ad Spend|$@{{{SPEND}}}K").line(f"Sales|$@{{{REVENUE}}}K"),
    )
    + geom_smooth(
        method="lm",
        color=SECONDARY,
        size=1.6,
        se=True,
        level=0.95,
        fill=SECONDARY,
        fill_alpha=0.15,
        tooltips=layer_tooltips().line("Fitted|@..y..").line("95% CI|[@..ymin.., @..ymax..]"),
    )
    + geom_label(
        x=annotation_x,
        y=annotation_y,
        label=annotation_text,
        size=4.5,
        color=INK,
        fill=ELEVATED_BG,
        label_size=0,
        family="sans-serif",
        hjust=0,
        vjust=1,
        alpha=0.92,
    )
    + labs(title="scatter-regression-linear · python · letsplot · anyplot.ai")
    + scale_x_continuous(expand=(0.03, 0))
    + scale_y_continuous(expand=(0.05, 0))
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        panel_grid_major=element_line(color=GRID_COLOR, size=0.6),
        panel_grid_minor=element_blank(),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        plot_title=element_text(size=16, color=INK),
        axis_line_x=element_line(color=INK_SOFT, size=0.6),
        axis_line_y=element_line(color=INK_SOFT, size=0.6),
        axis_ticks=element_blank(),
    )
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
