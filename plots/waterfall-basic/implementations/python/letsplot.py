""" anyplot.ai
waterfall-basic: Basic Waterfall Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, with a semantic exception for the profit/loss convention:
# green for gains, matte red for losses (both drawn from the Imprint pool),
# blue for the start/end total bars per the spec's "blue or gray" example.
BRAND = "#009E73"  # Position 1 - green (increase)
NEGATIVE = "#AE3030"  # Position 5 - matte red, semantic anchor for loss (decrease)
TOTAL = "#4467A3"  # Position 3 - blue (start/end totals)

# Columns: set these to your table's column names
STEP = "Step"  # role: category
AMOUNT = "Amount ($)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("pnl.csv").
# The first row is the start total, the middle rows are changes, the last row is the end total.
changes = [50000, 35000, 18000, -22000, -8000, -12000]
df = pd.DataFrame(
    {
        STEP: [
            "Starting Balance",
            "Product Sales",
            "Service Revenue",
            "Operating Costs",
            "Marketing",
            "Taxes",
            "Ending Balance",
        ],
        AMOUNT: [*changes, sum(changes)],
    }
)

# Plot: reads only df and the constants above
n = len(df)
values = df[AMOUNT].to_numpy(dtype=float)
is_end = np.arange(n) == n - 1
is_total = (np.arange(n) == 0) | is_end
running = np.cumsum(np.where(is_end, 0, values))
bar_from = np.where(is_end, 0, running - values)
bar_to = np.where(is_end, values, running)

bar_width = 0.35
x_positions = list(range(n))
bars = pd.DataFrame(
    {
        "step": df[STEP],
        "value": values,
        "ymin": np.minimum(bar_from, bar_to),
        "ymax": np.maximum(bar_from, bar_to),
        "color_type": np.where(is_total, "total", np.where(values >= 0, "positive", "negative")),
        "x_pos": x_positions,
        "xmin": [x - bar_width for x in x_positions],
        "xmax": [x + bar_width for x in x_positions],
    }
)
bars["label_y"] = (bars["ymin"] + bars["ymax"]) / 2
bars["running"] = np.where(is_end, values, running)
bars["delta_label"] = np.where(is_total, "", [f"{v:+,.0f}" for v in values])
bars["total_label"] = [f"${v:,.0f}" for v in bars["running"]]
# A decrease's running total sits centered under the bar, at the level where it ends; a bar that ends
# too close to zero keeps it above
is_decrease = ~is_total & (values < 0)
label_below = is_decrease & (bars["ymin"].to_numpy() > bars["ymax"].max() * 0.12)
# Delta sits inside a change bar: dark text on the green fill, light text on the red and blue fills
bars["delta_color"] = np.where(~is_total & (values >= 0), "#1A1A17", "#FAF8F1")
bars["tooltip_change"] = np.where(is_total, "Starting/ending total", bars["delta_label"])
label_gap = bars["ymax"].max() * 0.02

# Connector lines: each bar's post-change running total, carried to the next bar
connector_df = pd.DataFrame(
    {
        "x_start": [i + bar_width for i in range(n - 1)],
        "x_end": [i + 1 - bar_width for i in range(n - 1)],
        "y": bar_to[:-1],
    }
)

# Build waterfall chart
plot = (
    ggplot()
    # Draw bars using geom_rect with pre-computed coordinates; tooltip surfaces
    # the running-total range on hover, a lets-plot-specific interactive touch
    + geom_rect(
        data=bars,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="color_type"),
        color=INK_SOFT,
        size=0.8,
        tooltips=layer_tooltips().line("@step").line("Change|@tooltip_change").line("Running total|@total_label"),
    )
    # Connector lines between bars
    + geom_segment(
        data=connector_df,
        mapping=aes(x="x_start", xend="x_end", y="y", yend="y"),
        color=INK_SOFT,
        size=0.6,
        linetype="dashed",
    )
    # Change inside each change bar, colored to contrast with its fill
    + geom_text(
        data=bars[~is_total],
        mapping=aes(x="x_pos", y="label_y", label="delta_label", color="delta_color"),
        size=4,
        fontface="bold",
    )
    + scale_color_identity()
    # Running total above each bar, except decreases that end well above zero
    + geom_text(
        data=bars[~label_below],
        mapping=aes(x="x_pos", y="ymax", label="total_label"),
        color=INK,
        size=4,
        fontface="bold",
        nudge_y=label_gap,
        vjust="bottom",
    )
    # Running total centered below a decrease bar, at the level where the bar ends
    + geom_text(
        data=bars[label_below],
        mapping=aes(x="x_pos", y="ymin", label="total_label"),
        color=INK,
        size=4,
        fontface="bold",
        nudge_y=-label_gap,
        vjust="top",
    )
    # Colors: Imprint palette with a profit/loss semantic exception
    + scale_fill_manual(
        values={"positive": BRAND, "negative": NEGATIVE, "total": TOTAL},
        name="Change Type",
        labels={"positive": "Increase", "negative": "Decrease", "total": "Total"},
    )
    # X axis with category labels
    + scale_x_continuous(breaks=x_positions, labels=list(df[STEP]))
    # Y axis
    + scale_y_continuous(format="${,.0f}", limits=[0, bars["ymax"].max() * 1.1])
    # Labels
    + labs(title="waterfall-basic · python · letsplot · anyplot.ai", x="", y=AMOUNT)
    # Theme
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT, angle=30),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
    )
    + ggsize(800, 450)
)

# Save as PNG (scale 4x for 3200x1800)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)

# Save as HTML for interactivity
ggsave(plot, f"plot-{THEME}.html", path=".")
