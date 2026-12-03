"""anyplot.ai
spc-xbar-r: Statistical Process Control Chart (X-bar/R)
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: position 1 is the data color, position 5 the semantic red for signals
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DATA_COLOR = IMPRINT_PALETTE[0]
OOC_COLOR = IMPRINT_PALETTE[4]

# Constants: control chart factors for subgroups of n=5
A2 = 0.577
D3 = 0.0
D4 = 2.114
WARNING_SHARE = 2 / 3  # warning limits sit at two thirds of the control-limit distance
UPPER_WARNING = "UWL"
LOWER_WARNING = "LWL"
IN_CONTROL = "In control"
OUT_OF_CONTROL = "Out of control"

# Columns: set these to your table's column names
SAMPLE = "Sample number"  # role: sample_id
MEAN = "Sample mean (mm)"  # role: sample_mean
RANGE = "Sample range (mm)"  # role: sample_range
UCL = "UCL"  # role: ucl
LCL = "LCL"  # role: lcl
CENTER = "CL"  # role: center_line

# Data: replace this block with your own table, for example df = pd.read_csv("subgroups.csv")
# CNC shaft diameters, 30 subgroups of 5, with injected shifts and one spread outlier
np.random.seed(42)
measurements = np.random.normal(25.0, 0.05, (30, 5))
measurements[7] += 0.15
measurements[18] -= 0.18
measurements[24] += 0.12
measurements[11, 0] -= 0.16
measurements[11, 4] += 0.16
df = pd.DataFrame(
    {
        SAMPLE: np.arange(1, len(measurements) + 1),
        MEAN: measurements.mean(axis=1),
        RANGE: measurements.max(axis=1) - measurements.min(axis=1),
    }
)

# Plot: reads only df and the constants above
PANEL = "Chart"
VALUE = "Value (mm)"
STATUS = "Status"
LINE = "Line"
XBAR_PANEL = "X-bar chart: sample mean"
R_PANEL = "R chart: sample range"

grand_mean = df[MEAN].mean()
r_bar = df[RANGE].mean()
limits = {
    XBAR_PANEL: {
        UCL: grand_mean + A2 * r_bar,
        UPPER_WARNING: grand_mean + WARNING_SHARE * A2 * r_bar,
        CENTER: grand_mean,
        LOWER_WARNING: grand_mean - WARNING_SHARE * A2 * r_bar,
        LCL: grand_mean - A2 * r_bar,
    },
    R_PANEL: {
        UCL: D4 * r_bar,
        UPPER_WARNING: r_bar + WARNING_SHARE * (D4 * r_bar - r_bar),
        CENTER: r_bar,
        LCL: D3 * r_bar,
    },
}

points = pd.concat(
    [
        pd.DataFrame({PANEL: XBAR_PANEL, SAMPLE: df[SAMPLE], VALUE: df[MEAN]}),
        pd.DataFrame({PANEL: R_PANEL, SAMPLE: df[SAMPLE], VALUE: df[RANGE]}),
    ],
    ignore_index=True,
)
points[VALUE] = points[VALUE].round(4)  # the hover text shows four decimals
points[STATUS] = [
    OUT_OF_CONTROL if v > limits[p][UCL] or v < limits[p][LCL] else IN_CONTROL
    for p, v in points[[PANEL, VALUE]].itertuples(index=False)
]
points[PANEL] = pd.Categorical(points[PANEL], categories=[XBAR_PANEL, R_PANEL])

first, last = df[SAMPLE].min(), df[SAMPLE].max()
lines = pd.DataFrame(
    [
        {PANEL: panel, LINE: name, VALUE: value, "x0": first, "x1": last}
        for panel, panel_limits in limits.items()
        for name, value in panel_limits.items()
    ]
)
lines[PANEL] = pd.Categorical(lines[PANEL], categories=[XBAR_PANEL, R_PANEL])
labels = lines[lines[LINE].isin([UCL, CENTER, LCL])].assign(label_x=last + 0.9)


def segments(names, **style):
    """One geom_segment layer for the limit lines with the given names."""
    return geom_segment(
        data=lines[lines[LINE].isin(names)], mapping=aes(x="x0", xend="x1", y=VALUE, yend=VALUE), **style
    )


tip = layer_tooltips().line(f"{SAMPLE}|@{{{SAMPLE}}}").line(f"{VALUE}|@{{{VALUE}}}").line(f"{STATUS}|@{{{STATUS}}}")
in_control = points[points[STATUS] == IN_CONTROL]
out_of_control = points[points[STATUS] == OUT_OF_CONTROL]

plot = (
    ggplot(points, aes(x=SAMPLE, y=VALUE))
    + segments([UPPER_WARNING, LOWER_WARNING], linetype="dotted", color=INK_MUTED, size=0.8)
    + segments([UCL, LCL], linetype="dashed", color=INK_SOFT, size=1.0)
    + segments([CENTER], linetype="solid", color=INK, size=0.9)
    + geom_line(color=DATA_COLOR, size=1.5)
    + geom_point(data=in_control, color=DATA_COLOR, fill=PAGE_BG, size=5, shape=21, stroke=1.5, tooltips=tip)
    + geom_point(data=out_of_control, color=OOC_COLOR, fill=OOC_COLOR, size=6, shape=21, stroke=1.5, tooltips=tip)
    + geom_text(
        data=labels, mapping=aes(x="label_x", y=VALUE, label=LINE), size=5, color=INK_SOFT, fontface="bold", hjust=0
    )
    + facet_wrap(PANEL, nrow=2, scales="free_y", order=-1)
    + scale_x_continuous(breaks=list(range(int(first), int(last) + 1, 5)), limits=[first - 0.5, last + 3.5])
    + scale_y_continuous(expand=[0.12, 0])
    + labs(title="spc-xbar-r · python · letsplot · anyplot.ai", x=SAMPLE, y="Shaft diameter (mm)")
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=16, color=INK, face="bold"),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.6),
        axis_ticks=element_line(color=INK_SOFT, size=0.3),
        strip_text=element_text(size=12, color=INK, face="bold"),
        strip_background=element_blank(),
        legend_position="none",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
