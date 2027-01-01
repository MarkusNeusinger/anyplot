"""anyplot.ai
lollipop-basic: Basic Lollipop Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"

# Column constants
CATEGORY = "Product Category"  # role: category
VALUE = "Sales ($)"  # role: value
X_POS = "x_pos"  # role: extra
Y_START = "y_start"  # role: extra
VALUE_LABEL = "value_label"  # role: extra
LABEL_Y = "label_y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Electronics", "Clothing", "Home/Garden", "Sports", "Books", "Toys", "Grocery", "Beauty"],
        VALUE: [45200, 32800, 28500, 21300, 18900, 15600, 12400, 9800],
    }
)

# Plot
df = df.sort_values(VALUE, ascending=True).reset_index(drop=True)
df[X_POS] = range(len(df))
df[Y_START] = 0
df[VALUE_LABEL] = df[VALUE].apply(lambda v: f"${v:,.0f}")
df[LABEL_Y] = df[VALUE] + df[VALUE].max() * 0.085
y_ceiling = df[VALUE].max() * 1.25

# Stems + stroked dots + value labels with interactive tooltips
plot = (
    ggplot(df)
    + geom_segment(mapping=aes(x=X_POS, xend=X_POS, y=Y_START, yend=VALUE), size=1.5, color=BRAND)
    + geom_point(
        mapping=aes(x=X_POS, y=VALUE),
        shape=21,
        size=10,
        fill=BRAND,
        color=INK_SOFT,
        stroke=0.8,
        tooltips=layer_tooltips().line(f"@{{{CATEGORY}}}").line(f"Sales|@{VALUE_LABEL}"),
    )
    + geom_text(mapping=aes(x=X_POS, y=LABEL_Y, label=VALUE_LABEL), color=INK_SOFT, size=5.5, hjust=0.5)
    + scale_x_continuous(breaks=df[X_POS].tolist(), labels=df[CATEGORY].tolist())
    + scale_y_continuous(limits=[0, y_ceiling])
    + labs(x=CATEGORY, y=VALUE, title="lollipop-basic · python · letsplot · anyplot.ai")
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_blank(),
        axis_line_y=element_line(color=INK_SOFT, size=0.4),
        axis_line_x=element_blank(),
        axis_ticks=element_line(color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT, angle=45, hjust=1),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK, hjust=0.5),
        plot_margin=[20, 20, 30, 10],
        axis_tooltip=element_blank(),
    )
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
