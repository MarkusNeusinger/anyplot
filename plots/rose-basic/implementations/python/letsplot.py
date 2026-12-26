"""anyplot.ai
rose-basic: Basic Rose Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import math
import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_polar,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_bar,
    geom_label,
    gggrid,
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

# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %
BRAND = "#009E73"  # Imprint palette position 1 — the only series

# Constants
TITLE = "Adults Asleep by Hour of the Day (%) · rose-basic · python · letsplot · anyplot.ai"
RING_COUNT = 4  # rings, evenly spaced up to the outer one

# Columns
HOUR = "Hour"  # role: category
ASLEEP = "Adults asleep (%)"  # role: value

# Data - invented share of adults asleep at each hour of the day
hours = [f"{h}:00" for h in range(24)]
asleep = [82, 90, 94, 95, 92, 82, 64, 43, 27, 16, 10, 7, 5, 8, 6, 5, 4, 4, 3, 6, 14, 28, 48, 68]
df = pd.DataFrame({HOUR: hours, ASLEEP: asleep})

# Plot - rose chart: wedge radius is the share asleep, rings every 25 %
HOUR_POS = "hour_pos"  # position of each hour around the circle
df[HOUR_POS] = range(len(df))
magnitude = 10 ** math.floor(math.log10(df[ASLEEP].max()))
top = math.ceil(df[ASLEEP].max() / magnitude) * magnitude  # outer ring: next round value
rings = [top * k / RING_COUNT for k in range(1, RING_COUNT + 1)]
ring_labels = pd.DataFrame({HOUR_POS: [df[HOUR_POS].max() - 5.5] * len(rings), ASLEEP: rings})
ring_labels["text"] = [f"{r:g}%" for r in rings]

rose = (
    ggplot(df, aes(x=HOUR_POS, y=ASLEEP))
    + geom_bar(
        stat="identity",
        width=1.0,
        fill=BRAND,
        color=PAGE_BG,
        size=0.4,
        tooltips=layer_tooltips().title(f"@{{{HOUR}}}").line(f"@{{{ASLEEP}}}% of adults asleep"),
    )
    + geom_label(
        data=ring_labels,
        mapping=aes(x=HOUR_POS, y=ASLEEP, label="text"),
        fill=PAGE_BG,
        color=INK_SOFT,
        size=5,
        label_size=0,
        label_padding=0.15,
        tooltips="none",
    )
    + scale_x_continuous(
        breaks=df[HOUR_POS].tolist(), labels=df[HOUR].tolist(), limits=[-0.5, len(df) - 0.5], expand=[0, 0]
    )
    + scale_y_continuous(breaks=rings, limits=[0, top * 1.06], expand=[0, 0])
    + coord_polar(start=-math.pi / len(df))
    + labs(title=TITLE, x="", y="")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        panel_grid=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        plot_title=element_text(size=11, face="bold", color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_blank(),  # ring values sit on the rings, not at the left
        axis_title=element_blank(),
        axis_line=element_blank(),
        axis_line_x=element_blank(),
        axis_line_y=element_blank(),
        axis_ticks=element_blank(),
        axis_tooltip=element_blank(),
    )
)

# coord_polar keeps a fixed aspect and leaves the rest of the canvas transparent;
# a one-panel grid paints the whole square canvas with the page color.
plot = gggrid([rose]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
