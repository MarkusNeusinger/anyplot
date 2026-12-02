""" anyplot.ai
slope-basic: Basic Slope Chart (Slopegraph)
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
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
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "#C8C7BF" if THEME == "light" else "#333330"

# Imprint palette: position 1 (brand green) = increase, position 5 (matte red) = decrease
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DIRECTION_COLORS = {"Increase": IMPRINT_PALETTE[0], "Decrease": IMPRINT_PALETTE[4]}
DIRECTION_LINES = {"Increase": "solid", "Decrease": "dashed"}  # redundant cue besides color

# Columns: set these to your table's column names
ENTITY = "Product"  # role: entity
VALUE_START = "Q1 sales ($K)"  # role: value_start
VALUE_END = "Q4 sales ($K)"  # role: value_end

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
# Consumer electronics quarterly sales ($K), Q1 vs Q4, spread so end labels never collide.
df = pd.DataFrame(
    {
        ENTITY: [
            "Streaming Devices",
            "Gaming Consoles",
            "Laptops",
            "Tablets",
            "Smart TVs",
            "Headphones",
            "Monitors",
            "Speakers",
            "Cameras",
            "Smartphones",
        ],
        VALUE_START: [50, 72, 95, 118, 140, 162, 184, 206, 228, 250],
        VALUE_END: [55, 90, 140, 160, 222, 245, 115, 200, 270, 180],
    }
)

# Plot: reads only df and the constants above
segments = df.assign(
    x_start=0,
    x_end=1,
    change=df[VALUE_END] - df[VALUE_START],
    direction=lambda t: t["change"].map(lambda c: "Increase" if c > 0 else "Decrease"),
)

# Both endpoints of every line, with entity + value labels
ends = pd.concat(
    [
        pd.DataFrame(
            {"x": 0, "value": df[VALUE_START], "label": df[ENTITY] + " ($" + df[VALUE_START].astype(str) + "K)"}
        ),
        pd.DataFrame({"x": 1, "value": df[VALUE_END], "label": df[ENTITY] + " ($" + df[VALUE_END].astype(str) + "K)"}),
    ],
    ignore_index=True,
).assign(direction=lambda t: pd.concat([segments["direction"]] * 2, ignore_index=True))
left, right = ends[ends["x"] == 0], ends[ends["x"] == 1]

tooltips = (
    layer_tooltips()
    .title(f"@{{{ENTITY}}}")
    .line(f"{VALUE_START}|$@{{{VALUE_START}}}K")
    .line(f"{VALUE_END}|$@{{{VALUE_END}}}K")
    .line("Change|@change K")
)

lows, highs = df[[VALUE_START, VALUE_END]].min().min(), df[[VALUE_START, VALUE_END]].max().max()
pad = (highs - lows) * 0.08

plot = (
    ggplot()
    + geom_segment(
        data=segments,
        mapping=aes(x="x_start", y=VALUE_START, xend="x_end", yend=VALUE_END, color="direction", linetype="direction"),
        size=2.4,
        tooltips=tooltips,
    )
    + geom_point(data=ends, mapping=aes(x="x", y="value", color="direction"), size=6)
    + geom_text(
        data=left, mapping=aes(x="x", y="value", label="label"), hjust=1, nudge_x=-0.07, size=4.2, color=INK_SOFT
    )
    + geom_text(
        data=right, mapping=aes(x="x", y="value", label="label"), hjust=0, nudge_x=0.07, size=4.2, color=INK_SOFT
    )
    + scale_color_manual(name="Change", values=DIRECTION_COLORS)
    + scale_linetype_manual(name="Change", values=DIRECTION_LINES)
    + scale_x_continuous(breaks=[0, 1], labels=[VALUE_START, VALUE_END], limits=[-0.75, 1.75])
    + scale_y_continuous(limits=[lows - pad, highs + pad])
    + labs(title="slope-basic · python · letsplot · anyplot.ai", x="", y="Sales ($K)")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_y=element_line(color=GRID_COLOR, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, color=INK),
        axis_title_y=element_text(size=12, color=INK),
        axis_title_x=element_blank(),
        axis_text_x=element_text(size=12, color=INK_SOFT),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save: scale=4 on ggsize(800, 450) -> 3200 x 1800 px
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
