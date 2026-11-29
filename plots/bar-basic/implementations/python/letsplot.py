"""anyplot.ai
bar-basic: Basic Bar Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-29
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
    geom_bar,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    position_nudge,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: a single series takes the first position
BRAND = "#009E73"

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
REVENUE = "Quarterly Revenue ($)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Electronics", "Clothing", "Sports", "Home & Garden", "Toys & Games", "Books"],
        REVENUE: [45200, 32800, 31400, 28500, 19800, 18900],
    }
)

# Plot: reads only df and the constants above
top = df[REVENUE].max()

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_grid_major_y=element_line(color=GRID, size=0.3),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK),
)

plot = (
    ggplot(df, aes(x=DEPARTMENT, y=REVENUE))
    + geom_bar(
        fill=BRAND,
        color=PAGE_BG,
        stat="identity",
        width=0.7,
        tooltips=layer_tooltips().title(f"@{{{DEPARTMENT}}}").line(f"Revenue|$@{{{REVENUE}}}"),
    )
    + geom_text(
        aes(label=REVENUE),
        position=position_nudge(y=top * 0.04),
        size=4,
        label_format="${,d}",
        color=INK,
        fontface="bold",
    )
    + labs(title="bar-basic · python · letsplot · anyplot.ai")
    + scale_y_continuous(limits=[0, top * 1.12], format="${,.0f}", expand=[0, 0, 0, 0])
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
