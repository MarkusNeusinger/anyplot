"""anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
VERTICAL = "vertical"  # a span along the x-axis; any other Direction spans the y-axis

# Columns: set these to your table's column names
START = "Start"  # role: start
END = "End"  # role: end
DIRECTION = "Direction"  # role: direction
LABEL = "Highlighted Region"  # role: extra
YEAR = "Year"  # role: extra
PRICE = "Price ($)"  # role: extra

# Data: replace this block with your own table. Rows with a Direction are spans,
# rows with a Year and Price are the line they highlight.
np.random.seed(42)
years = np.linspace(2006, 2016, 100)
price = 100 + np.cumsum(np.random.randn(100) * 2)
recession_mask = (years >= 2008) & (years < 2010)
price[recession_mask] -= np.linspace(0, 25, recession_mask.sum())
price[years >= 2010] -= 25
price = price + np.abs(price.min()) + 50

df = pd.concat(
    [
        pd.DataFrame({YEAR: years, PRICE: price}),
        pd.DataFrame(
            {
                START: [2008, 145],
                END: [2009, 165],
                DIRECTION: ["vertical", "horizontal"],
                LABEL: ["Recession Period", "Risk Zone"],
            }
        ),
    ],
    ignore_index=True,
)

# Plot
series = df.dropna(subset=[YEAR, PRICE])
spans = df.dropna(subset=[DIRECTION]).reset_index(drop=True)
is_vertical = spans[DIRECTION] == VERTICAL
pad = (series[PRICE].max() - series[PRICE].min()) * 0.05
spans["xmin"] = np.where(is_vertical, spans[START], series[YEAR].min())
spans["xmax"] = np.where(is_vertical, spans[END], series[YEAR].max())
spans["ymin"] = np.where(is_vertical, series[PRICE].min() - pad, spans[START])
spans["ymax"] = np.where(is_vertical, series[PRICE].max() + pad, spans[END])

# Text label inside each horizontal span, at its lower right corner
zones = spans[~is_vertical]
zone_label = pd.DataFrame({"x": zones["xmax"] - 0.3, "y": zones["ymin"] + 2.5, "text": zones[LABEL]})

plot = (
    ggplot()
    + geom_rect(data=spans, mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill=LABEL), alpha=0.25)
    + geom_line(data=series, mapping=aes(x=YEAR, y=PRICE), color=IMPRINT_PALETTE[0], size=1.2)
    + geom_text(data=zone_label, mapping=aes(x="x", y="y", label="text"), ha="right", size=5, color=INK_SOFT)
    + scale_fill_manual(values=IMPRINT_PALETTE[1:], limits=spans[LABEL].tolist())
    + labs(x=YEAR, y=PRICE, title="span-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
