""" anyplot.ai
lollipop-basic: Basic Lollipop Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os
import sys


# Prevent circular import: remove this script's directory from sys.path so
# "from plotnine import ..." resolves to the installed library, not this file.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    labs,
    scale_y_continuous,
    theme,
    theme_minimal,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1

# Columns: set these to your table's column names
CATEGORY = "Product Category"  # role: category
VALUE = "Sales (thousands $)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Electronics",
            "Furniture",
            "Clothing",
            "Groceries",
            "Sports",
            "Books",
            "Toys",
            "Beauty",
            "Garden",
            "Automotive",
        ],
        VALUE: [245, 198, 176, 152, 134, 118, 95, 87, 72, 58],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(VALUE, ascending=True).reset_index(drop=True)
df[CATEGORY] = pd.Categorical(df[CATEGORY], categories=df[CATEGORY], ordered=True)
df["label"] = df[VALUE].astype(str) + "k"
top = df[VALUE].max()

plot = (
    ggplot(df, aes(x=CATEGORY, y=VALUE))
    + geom_segment(aes(x=CATEGORY, xend=CATEGORY, y=0, yend=VALUE), color=BRAND, size=0.6)
    + geom_point(color=BRAND, fill=BRAND, size=5)
    + geom_text(
        aes(label="label"),
        color=INK_SOFT,
        size=8,  # plotnine sizes geom_text in points, matching the 8 pt tick labels
        nudge_y=top * 0.05,
        va="bottom",
    )
    + scale_y_continuous(limits=(0, top * 1.15))
    + labs(title="lollipop-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_text(angle=45, ha="right", color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        plot_title=element_text(size=12, color=INK),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=INK, alpha=0.15, size=0.3),
    )
)

ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
