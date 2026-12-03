"""anyplot.ai
count-basic: Basic Count Plot
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-11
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
    ggsize,
    labs,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: a single categorical variable uses position 1 for every bar
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
RESPONSE = "Customer satisfaction rating"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
# One row per respondent. Rows are listed in Likert order (Excellent -> Very Poor);
# lets-plot keeps the order of first appearance on the axis.
counts = {"Excellent": 45, "Good": 78, "Average": 52, "Poor": 23, "Very Poor": 12}
df = pd.DataFrame({RESPONSE: [level for level, n in counts.items() for _ in range(n)]})

# Plot: geom_bar()'s default stat='count' tallies the raw observations directly.
# Two geom_text layers annotate each bar with its count (bold, larger) and its
# share of all observations (lighter, smaller). Dark ink sits on the green bars
# with the same contrast in both themes, because the bar color never changes.
LABEL_INK = "#1A1A17"
plot = (
    ggplot(df, aes(x=RESPONSE))
    + geom_bar(fill=IMPRINT_PALETTE[0], width=0.62, color=PAGE_BG, size=0.6)
    + geom_text(
        aes(y="..count..", label="..count.."), stat="count", color=LABEL_INK, size=5.2, fontface="bold", vjust=1.5
    )
    + geom_text(
        aes(y="..count..", label="..sumpct.."),
        stat="count",
        label_format="{.0f}%",
        color=LABEL_INK,
        size=4.2,
        vjust=4.2,
    )
    + labs(
        x=RESPONSE,
        y="Number of responses",
        title="count-basic · python · letsplot · anyplot.ai",
        caption=f"n = {len(df)} survey respondents",
    )
    + scale_y_continuous(expand=[0, 0], limits=[0, df[RESPONSE].value_counts().max() * 1.1])
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=INK_SOFT, size=0.3),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        plot_caption=element_text(size=9, color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save as PNG (scale 4x for 3200 x 1800 px) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
