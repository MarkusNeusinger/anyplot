""" anyplot.ai
step-basic: Basic Step Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_step,
    ggplot,
    labs,
    scale_x_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
BRAND = "#009E73"
ACCENT = "#C475FD"

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SALES = "Cumulative Sales (thousands)"  # role: y
MONTH_LABEL = "Month label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        MONTH: list(range(1, 13)),
        MONTH_LABEL: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        SALES: [12, 12, 27, 27, 45, 58, 58, 73, 89, 89, 105, 120],
    }
)

# Plot: reads only df and the constants above
plot = (
    ggplot(df, aes(x=MONTH, y=SALES))
    + geom_step(color=BRAND, size=1.0, direction="hv")
    + geom_point(color=ACCENT, size=2.5, stroke=0.4)
    + scale_x_continuous(breaks=df[MONTH].tolist(), labels=df[MONTH_LABEL].tolist())
    + labs(title="step-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK, weight="bold"),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
