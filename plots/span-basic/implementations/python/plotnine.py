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
VERTICAL = "vertical"  # the spec's direction value for a span along the x-axis

# Columns: set these to your table's column names
START = "start"  # role: start
END = "end"  # role: end
DIRECTION = "direction"  # role: direction
YEAR = "Year"  # role: extra
PRICE = "Price ($)"  # role: extra
REGION = "Highlighted Region"  # role: extra

# Data: replace this block with your own table: one row per span (start, end, direction, region)
# and one row per point of the underlying series (Year, Price)
np.random.seed(42)
years = np.linspace(2006, 2016, 100)
price = 100 + np.cumsum(np.random.randn(100) * 2)
recession_mask = (years >= 2008) & (years < 2010)
price[recession_mask] -= np.linspace(0, 25, recession_mask.sum())
price[years >= 2010] -= 25
price = price + np.abs(price.min()) + 50

df = pd.concat(
    [
        pd.DataFrame(
            {
                START: [2008, 145],
                END: [2009, 165],
                DIRECTION: ["vertical", "horizontal"],
                REGION: ["Recession Period", "Risk Zone"],
            }
        ),
        pd.DataFrame({YEAR: years, PRICE: price}),
    ],
    ignore_index=True,
)

# Plot
spans = df[df[DIRECTION].notna()]
series = df[df[YEAR].notna()]
vertical = spans[DIRECTION] == VERTICAL
rects = pd.DataFrame(
    {
        "xmin": np.where(vertical, spans[START], -np.inf),
        "xmax": np.where(vertical, spans[END], np.inf),
        "ymin": np.where(vertical, -np.inf, spans[START]),
        "ymax": np.where(vertical, np.inf, spans[END]),
        REGION: spans[REGION],
    }
)

# In-span labels: inside each horizontal span, at the left edge of the series where the line is above the band
horizontal = spans[~vertical]
label = pd.DataFrame(
    {"x": series[YEAR].min() + 0.1, "y": (horizontal[START] + horizontal[END]) / 2, "text": horizontal[REGION]}
)

plot = (
    ggplot()
    + geom_rect(data=rects, mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill=REGION), alpha=0.25)
    + geom_line(data=series, mapping=aes(x=YEAR, y=PRICE), color=IMPRINT_PALETTE[0], size=1.2)
    + geom_text(data=label, mapping=aes(x="x", y="y", label="text"), ha="left", size=7, color=INK_SOFT)
    + scale_fill_manual(values=IMPRINT_PALETTE[1:], limits=spans[REGION].tolist())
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
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
