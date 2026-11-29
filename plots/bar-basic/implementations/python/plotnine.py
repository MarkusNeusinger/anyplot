""" anyplot.ai
bar-basic: Basic Bar Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-29
"""

import os
import sys


# Remove this file's directory from sys.path to prevent self-import
# (this file is named plotnine.py, same as the library being imported)
_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _dir]

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_bar,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — accent on the leading bar

title = "bar-basic · python · plotnine · anyplot.ai"

# Columns
CATEGORY = "Product Category"  # role: category
VALUE = "Sales (USD)"  # role: value
LEADER = "Leader"  # role: extra
LABEL = "Label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Electronics", "Clothing", "Home & Garden", "Sports", "Books", "Toys"],
        VALUE: [45200, 31400, 30800, 19700, 15300, 12400],
    }
)

# Plot
df = df.sort_values(VALUE, ascending=False).reset_index(drop=True)
df[LEADER] = df[VALUE] == df[VALUE].max()
df[LABEL] = df[VALUE].apply(lambda v: f"${v:,.0f}")

plot = (
    ggplot(df, aes(x=CATEGORY, y=VALUE, fill=LEADER))
    + geom_bar(stat="identity", width=0.7, show_legend=False)
    + scale_fill_manual(values={True: BRAND, False: INK_MUTED})
    + geom_text(aes(label=LABEL), va="bottom", size=9, color=INK, nudge_y=df[VALUE].max() * 0.013)
    + scale_y_continuous(labels=lambda vals: [f"${v / 1000:.0f}K" for v in vals], limits=(0, df[VALUE].max() * 1.1))
    + scale_x_discrete(limits=df[CATEGORY].tolist(), expand=(0.05, 0.4))
    + labs(title=title)
    + theme_minimal(base_size=8, base_family="sans-serif")
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 10}),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 8}),
        axis_title_y=element_text(size=10, color=INK, margin={"r": 8}),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_text(rotation=0, ha="center"),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(alpha=0.15, size=0.4, color=INK),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_border=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_margin=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
