"""anyplot.ai
bar-pareto: Pareto Chart with Cumulative Line
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot import ggsave


LetsPlot.setup_html()  # noqa: F405

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_COLOR = "#E0DFD8" if THEME == "light" else "#2A2A27"

# Imprint palette — canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # brand green — the vital few
CUMLINE_COLOR = IMPRINT_PALETTE[1]  # lavender — cumulative percentage line
THRESHOLD_COLOR = "#DDCC77"  # amber — warning/caution semantic anchor

# Constants
THRESHOLD = 80  # the 80/20 reference, in percent

# Columns: set these to your table's column names
DEFECT = "Defect type"  # role: category
FREQUENCY = "Frequency (count)"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("defects.csv")
df = pd.DataFrame(
    {
        DEFECT: ["Scratches", "Dents", "Misalignment", "Cracks", "Discoloration", "Burrs", "Warping", "Contamination"],
        FREQUENCY: [186, 145, 98, 72, 54, 38, 27, 16],
    }
)

# Plot
df = df.sort_values(FREQUENCY, ascending=False).reset_index(drop=True)
n_bars = len(df)
total = df[FREQUENCY].sum()
df["pos"] = np.arange(1, n_bars + 1)
df["cum_pct"] = df[FREQUENCY].cumsum() / total * 100
df["cum_count"] = df["cum_pct"] / 100 * total  # cumulative line drawn on the count scale
df["cum_label"] = df["cum_pct"].map(lambda p: f"{p:.0f}%")
# Vital few: bars up to and including the first one that reaches the threshold
before = df["cum_pct"].shift(fill_value=0)
df["bar_color"] = np.where(before < THRESHOLD, BRAND, INK_MUTED)

# Right-hand percentage axis, drawn at the panel edge: the count axis spans 0..total, so a
# percentage p sits at p/100 * total
axis_x = n_bars + 0.5
pct_ticks = pd.DataFrame({"pct": np.arange(20, 101, 20)})
pct_ticks["y"] = pct_ticks["pct"] / 100 * total
pct_ticks["label"] = pct_ticks["pct"].map(lambda p: f"{p}%")
pct_ticks["x"] = axis_x
pct_ticks["xend"] = axis_x + 0.12
axis_line = pd.DataFrame({"x": [axis_x], "y": [0], "yend": [total]})
threshold_line = pd.DataFrame({"x": [0.4], "xend": [axis_x], "y": [THRESHOLD / 100 * total]})
pct_ticks["label_x"] = axis_x + 0.2
axis_title = pd.DataFrame({"x": [axis_x + 1.05], "y": [total / 2], "label": ["Cumulative share (%)"]})

title = "bar-pareto · python · letsplot · anyplot.ai"
title_size = max(round(16 * 67 / len(title)) if len(title) > 67 else 16, 11)

plot = (
    ggplot(df, aes(x="pos"))  # noqa: F405
    + geom_bar(  # noqa: F405
        aes(y=FREQUENCY, fill="bar_color"),  # noqa: F405
        stat="identity",
        width=0.72,
        tooltips=layer_tooltips()  # noqa: F405
        .title(f"@{{{DEFECT}}}")
        .line(f"Count|@{{{FREQUENCY}}}")
        .line("Cumulative|@cum_label"),
        show_legend=False,
    )
    + scale_fill_identity()  # noqa: F405
    # Cumulative percentage line and its markers, centred over each bar
    + geom_line(aes(y="cum_count"), color=CUMLINE_COLOR, size=2.0)  # noqa: F405
    + geom_point(  # noqa: F405
        aes(y="cum_count"),  # noqa: F405
        color=CUMLINE_COLOR,
        fill=PAGE_BG,
        size=5,
        shape=21,
        stroke=2.0,
    )
    # 80% threshold reference line (amber warning anchor), across the percentage axis
    + geom_segment(  # noqa: F405
        data=threshold_line,
        mapping=aes(x="x", xend="xend", y="y", yend="y"),  # noqa: F405
        color=THRESHOLD_COLOR,
        size=1.0,
        linetype="dashed",
        inherit_aes=False,
    )
    # Cumulative share of the vital few, named above their markers
    + geom_text(  # noqa: F405
        data=df[df["bar_color"] == BRAND],
        mapping=aes(x="pos", y="cum_count", label="cum_label"),  # noqa: F405
        color=CUMLINE_COLOR,
        size=5,
        vjust=-1.9,
        fontface="bold",
    )
    # Right-hand percentage axis: line, ticks, tick labels and title
    + geom_segment(  # noqa: F405
        data=axis_line,
        mapping=aes(x="x", xend="x", y="y", yend="yend"),  # noqa: F405
        color=INK_SOFT,
        size=0.6,
        inherit_aes=False,
    )
    + geom_segment(  # noqa: F405
        data=pct_ticks,
        mapping=aes(x="x", xend="xend", y="y", yend="y"),  # noqa: F405
        color=INK_SOFT,
        size=0.6,
        inherit_aes=False,
    )
    + geom_text(  # noqa: F405
        data=pct_ticks,
        mapping=aes(x="label_x", y="y", label="label"),  # noqa: F405
        color=INK_SOFT,
        size=5.6,
        hjust=0.0,
        inherit_aes=False,
    )
    + geom_text(  # noqa: F405
        data=axis_title,
        mapping=aes(x="x", y="y", label="label"),  # noqa: F405
        color=INK,
        size=6,
        angle=-90,
        inherit_aes=False,
    )
    + scale_x_continuous(  # noqa: F405
        breaks=df["pos"].tolist(), labels=df[DEFECT].tolist(), limits=[0.4, axis_x + 1.3], expand=[0, 0]
    )
    + scale_y_continuous(limits=[0, total * 1.06], expand=[0, 0])  # noqa: F405
    + labs(x=DEFECT, y=FREQUENCY, title=title, caption="Line: cumulative %  ·  Dashed: 80% threshold")  # noqa: F405
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        axis_text_x=element_text(angle=45, hjust=1, size=14, color=INK_SOFT),  # noqa: F405
        axis_text_y=element_text(size=14, color=INK_SOFT),  # noqa: F405
        axis_title=element_text(size=14, color=INK),  # noqa: F405
        plot_title=element_text(size=title_size, hjust=0.5, face="bold", color=INK),  # noqa: F405
        plot_caption=element_text(size=12, color=INK_SOFT, hjust=0.5),  # noqa: F405
        panel_grid_major_x=element_blank(),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        panel_grid_major_y=element_line(color=GRID_COLOR, size=0.3),  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        axis_line_x=element_line(color=INK_SOFT),  # noqa: F405
        axis_line_y=element_line(color=INK_SOFT),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
        plot_margin=[20, 20, 10, 10],
    )
    + ggsize(800, 450)  # noqa: F405
)

# Save — scale=4 yields 3200×1800 px from the 800×450 base
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
