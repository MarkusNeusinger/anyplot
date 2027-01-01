"""anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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
MONTH_LABEL = "Month name"  # role: extra
PRODUCT_LINES = ["Electronics", "Clothing", "Home Goods"]  # role: y
SALES = "Sales (thousands USD)"  # role: extra
PRODUCT_LINE = "Product Line"  # role: extra

# Data: monthly sales for 3 product lines over 12 months, one column per line; replace with
# your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
months = np.arange(1, 13)
month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Realistic sales trajectories with distinct shapes
electronics = 150 + np.cumsum(np.random.randn(12) * 8) + np.linspace(0, 40, 12)
clothing = 120 + np.cumsum(np.random.randn(12) * 6) + np.sin(np.linspace(0, 2 * np.pi, 12)) * 20
home_goods = 90 + np.cumsum(np.random.randn(12) * 5) + np.linspace(0, 25, 12)

df = pd.DataFrame(
    {
        MONTH: months,
        MONTH_LABEL: month_labels,
        PRODUCT_LINES[0]: electronics,
        PRODUCT_LINES[1]: clothing,
        PRODUCT_LINES[2]: home_goods,
    }
)

# Plot
long_df = df.melt(id_vars=[MONTH, MONTH_LABEL], value_vars=PRODUCT_LINES, var_name=PRODUCT_LINE, value_name=SALES)
series = PRODUCT_LINES
# The first series leads: drawn thick and opaque while the others recede
lead_df = long_df[long_df[PRODUCT_LINE] == series[0]]
other_df = long_df[long_df[PRODUCT_LINE] != series[0]]

# Legend swatches carry each series' own alpha
legend_alpha = [1.0] + [0.55] * (len(series) - 1)
legend_size = [4.5] + [2.5] * (len(series) - 1)

# Distinctive lets-plot feature: interactive per-point tooltips surfaced in the saved HTML.
line_tooltips = layer_tooltips().title("^color").line(f"{MONTH}|@{{{MONTH_LABEL}}}").line(f"{SALES}|@{{{SALES}}}")

plot = (
    ggplot(long_df, aes(x=MONTH, y=SALES, color=PRODUCT_LINE))
    + geom_line(data=other_df, size=0.9, alpha=0.55, tooltips=line_tooltips)
    + geom_point(data=other_df, size=2.5, alpha=0.55, tooltips=line_tooltips)
    + geom_line(data=lead_df, size=2.2, alpha=1.0, tooltips=line_tooltips)
    + geom_point(data=lead_df, size=4.5, alpha=1.0, tooltips=line_tooltips)
    + scale_color_manual(values=dict(zip(series, IMPRINT_PALETTE, strict=False)), breaks=series)
    + guides(color=guide_legend(override_aes={"alpha": legend_alpha, "size": legend_size}))
    + scale_x_continuous(breaks=df[MONTH].tolist(), labels=df[MONTH_LABEL].tolist())
    + labs(title="line-multi · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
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

# Save PNG (scale 4x for canonical 3200 x 1800 px)
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")

# Save HTML for interactivity (custom tooltips)
ggsave(plot, f"plot-{THEME}.html", path=".")
