""" anyplot.ai
polar-basic: Basic Polar Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import math
import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_polar,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_text,
    gggrid,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1

# Constants
RING_COUNT = 4  # about four faint rings between the centre and the largest value

# Columns: set these to your table's column names
MONTH = "Month"  # role: theta
SALES = "Sales (thousand euros)"  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        MONTH: ["January", "February", "March", "April", "May", "June"]
        + ["July", "August", "September", "October", "November", "December"],
        SALES: [9, 12, 28, 55, 74, 62, 40, 30, 33, 26, 17, 21],
    }
)

# Plot: reads only df and the constants above
n = len(df)
ANGLE = "angle"
LABEL = "label"
df[ANGLE] = np.arange(n)
df[LABEL] = df[SALES].map(lambda v: f"{v:g} thousand euros")

# Repeat the first row at the end of the cycle to close the line
closing_row = df.iloc[[0]].copy()
closing_row[ANGLE] = n
df_path = pd.concat([df, closing_row], ignore_index=True)

# Rings at every step up to the first one that reaches the largest value; the centre is zero
raw_step = df[SALES].max() / RING_COUNT
magnitude = 10 ** math.floor(math.log10(raw_step))
ring_step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
radius_max = math.ceil(df[SALES].max() / ring_step) * ring_step
ring_breaks = [ring_step * k for k in range(1, round(radius_max / ring_step) + 1)]
ring_labels = pd.DataFrame(
    {ANGLE: [0.5] * len(ring_breaks), SALES: ring_breaks, LABEL: [f"{r:g}" for r in ring_breaks]}
)

# Hover shows only the month and its value
point_tooltips = layer_tooltips().title(f"@{{{MONTH}}}").line(f"@{{{LABEL}}}")

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_x=element_blank(),
    panel_grid_major_y=element_line(color=GRID, size=0.5),
    panel_grid_minor=element_blank(),
    axis_title=element_blank(),
    axis_text_x=element_text(color=INK_SOFT, size=12),
    axis_text_y=element_blank(),
    axis_ticks=element_blank(),
    axis_line=element_blank(),
    axis_tooltip=element_blank(),
    plot_title=element_text(color=INK, size=13),
)

plot = (
    ggplot(df_path, aes(x=ANGLE, y=SALES))
    + geom_path(color=BRAND, size=1.2, tooltips="none")
    + geom_point(data=df, color=BRAND, size=4, tooltips=point_tooltips)
    + geom_text(data=ring_labels, mapping=aes(x=ANGLE, y=SALES, label=LABEL), color=INK_SOFT, size=5, tooltips="none")
    + scale_x_continuous(breaks=list(range(n)), labels=list(df[MONTH]), limits=[0, n], expand=[0, 0])
    + scale_y_continuous(breaks=ring_breaks, limits=[0, radius_max], expand=[0, 0])
    + coord_polar(theta="x", start=0, direction=1)
    + labs(title="Garden Center Sales (thousand euros) · polar-basic · python · letsplot · anyplot.ai")
    + anyplot_theme
)

# The one-panel grid paints the whole square canvas in the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
