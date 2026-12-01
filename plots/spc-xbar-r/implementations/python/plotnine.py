"""anyplot.ai
spc-xbar-r: Statistical Process Control Chart (X-bar/R)
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Prevent this file from shadowing the installed plotnine package
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_wrap,
    geom_hline,
    geom_label,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_identity,
    scale_shape_identity,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette assignments
TEAL = "#009E73"  # Imprint[0] — primary data line / in-control points
BLUE = "#4467A3"  # Imprint[2] — center line
RED = "#AE3030"  # Imprint[4] — UCL/LCL limits and out-of-control points
AMBER = "#DDCC77"  # ANYPLOT_AMBER — warning limits (±2σ)

# Constants — control chart constants for subgroups of n=5
A2 = 0.577
D3 = 0.0
D4 = 2.114
WARNING_SHARE = 2 / 3  # warning limits sit at two thirds of the way to the control limits (±2 sigma of ±3 sigma)
LABEL_GAP = 0.30  # minimum gap between right-edge labels, as a share of the limit range

# Columns: set these to your table's column names
SAMPLE_ID = "Sample Number"  # role: sample_id
SAMPLE_MEAN = "Sample mean (mm)"  # role: sample_mean
SAMPLE_RANGE = "Sample range (mm)"  # role: sample_range
UCL = "UCL"  # role: ucl
LCL = "LCL"  # role: lcl
CENTER_LINE = "CL"  # role: center_line
CHART = "Chart"  # role: extra
VALUE = "Measurement (mm)"  # role: extra
OOC = "Out of control"  # role: extra
COLOR = "Color"  # role: extra
POINT_SIZE = "Point size"  # role: extra
POINT_SHAPE = "Point shape"  # role: extra
LIMIT_Y = "Limit value"  # role: extra
LABEL_Y = "Label position"  # role: extra
FILL = "Label fill"  # role: extra
LIMIT = "Limit"  # role: extra
LABELLED = "Labelled"  # role: extra
LABEL_COLOR = "Label color"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("samples.csv")
# CNC shaft diameter measurements, subgroups of n=5
np.random.seed(42)
n_samples = 30
subgroup_size = 5
target = 25.0
process_std = 0.02
measurements = np.random.normal(target, process_std, (n_samples, subgroup_size))

# Inject out-of-control signals
measurements[7] += 0.06  # Upward mean shift
measurements[18] -= 0.07  # Downward mean shift
measurements[24] += np.array([0.06, -0.05, 0.06, -0.05, 0.06])  # Elevated variability

df = pd.DataFrame(
    {
        SAMPLE_ID: np.arange(1, n_samples + 1),
        SAMPLE_MEAN: measurements.mean(axis=1),
        SAMPLE_RANGE: measurements.max(axis=1) - measurements.min(axis=1),
    }
)

# Plot: reads only df and the constants above
xbar_bar = df[SAMPLE_MEAN].mean()
r_bar = df[SAMPLE_RANGE].mean()

xbar_ucl = xbar_bar + A2 * r_bar
xbar_lcl = xbar_bar - A2 * r_bar
r_ucl = D4 * r_bar
r_lcl = D3 * r_bar

CHART_XBAR = "X̄ Chart · Sample Mean (mm)"
CHART_R = "R Chart · Sample Range (mm)"
chart_order = [CHART_XBAR, CHART_R]

# Per chart: the plotted statistic, its center line and its lower/upper control limits
charts = {CHART_XBAR: (SAMPLE_MEAN, xbar_bar, xbar_lcl, xbar_ucl), CHART_R: (SAMPLE_RANGE, r_bar, r_lcl, r_ucl)}

parts = []
limit_rows = []
for chart_name, (column, center, lcl, ucl) in charts.items():
    values = df[column]
    out = (values > ucl) | (values < lcl)
    parts.append(
        pd.DataFrame(
            {
                SAMPLE_ID: df[SAMPLE_ID],
                VALUE: values,
                CHART: chart_name,
                OOC: out,
                COLOR: np.where(out, RED, TEAL),
                POINT_SIZE: np.where(out, 4.0, 2.5),
                POINT_SHAPE: np.where(out, "D", "o"),
            }
        )
    )
    # Control limit lines: label and level per line (R chart LCL sits at 0 and gets no label)
    limit_rows += [
        {CHART: chart_name, LIMIT_Y: ucl, LIMIT: UCL, COLOR: RED, LABELLED: True},
        {CHART: chart_name, LIMIT_Y: lcl, LIMIT: LCL, COLOR: RED, LABELLED: column == SAMPLE_MEAN},
        {CHART: chart_name, LIMIT_Y: center, LIMIT: CENTER_LINE, COLOR: BLUE, LABELLED: True},
        {
            CHART: chart_name,
            LIMIT_Y: center + WARNING_SHARE * (ucl - center),
            LIMIT: "UWL",
            COLOR: AMBER,
            LABELLED: True,
        },
        {
            CHART: chart_name,
            LIMIT_Y: max(0, center - WARNING_SHARE * (center - lcl)),
            LIMIT: "LWL",
            COLOR: AMBER,
            LABELLED: True,
        },
    ]

points = pd.concat(parts, ignore_index=True)
points[CHART] = pd.Categorical(points[CHART], categories=chart_order, ordered=True)

all_lines = pd.DataFrame(limit_rows)
all_lines[CHART] = pd.Categorical(all_lines[CHART], categories=chart_order, ordered=True)
cl_lines = all_lines[all_lines[LIMIT] == CENTER_LINE]
ucl_lcl_lines = all_lines[all_lines[LIMIT].isin([UCL, LCL])]
warn_lines = all_lines[all_lines[LIMIT].isin(["UWL", "LWL"])]

# Right-edge labels with de-overlap logic to reduce crowding
label_df = all_lines[all_lines[LABELLED]].copy()
label_df[SAMPLE_ID] = df[SAMPLE_ID].max() + 0.8
label_df[LABEL_Y] = label_df[LIMIT_Y].astype(float)

for chart_name in chart_order:
    chart_labels = label_df[label_df[CHART] == chart_name].sort_values(LIMIT_Y)
    vals = chart_labels[LIMIT_Y].to_numpy(dtype=float)
    min_gap = (vals[-1] - vals[0]) * LABEL_GAP
    adjusted = vals.copy()
    for i in range(1, len(adjusted)):
        if adjusted[i] - adjusted[i - 1] < min_gap:
            adjusted[i] = adjusted[i - 1] + min_gap
    adjusted += np.mean(vals) - np.mean(adjusted)
    label_df.loc[chart_labels.index, LABEL_Y] = adjusted

label_df[FILL] = ELEVATED_BG
label_df[LABEL_COLOR] = np.where(label_df[LIMIT].isin(["UWL", "LWL"]), INK, label_df[COLOR])

plot = (
    ggplot(points, aes(x=SAMPLE_ID, y=VALUE))
    + geom_hline(aes(yintercept=LIMIT_Y, color=COLOR), data=cl_lines, size=1.2, linetype="solid")
    + geom_hline(aes(yintercept=LIMIT_Y, color=COLOR), data=ucl_lcl_lines, size=0.9, linetype="dashed")
    + geom_hline(aes(yintercept=LIMIT_Y, color=COLOR), data=warn_lines, size=0.6, linetype="dotted", alpha=0.85)
    + geom_line(color=TEAL, size=0.9, alpha=0.55)
    + geom_point(aes(color=COLOR, size=POINT_SIZE, shape=POINT_SHAPE), stroke=0.8)
    + geom_label(
        aes(x=SAMPLE_ID, y=LABEL_Y, label=LIMIT, color=LABEL_COLOR, fill=FILL),
        data=label_df,
        size=7,
        ha="left",
        fontweight="bold",
        label_size=0,
        alpha=0.9,
    )
    + scale_color_identity()
    + scale_size_identity()
    + scale_shape_identity()
    + scale_fill_identity()
    + scale_x_continuous(
        breaks=df[SAMPLE_ID].iloc[::2].tolist(), limits=(df[SAMPLE_ID].min() - 0.5, df[SAMPLE_ID].max() + 3.2)
    )
    + scale_y_continuous(expand=(0.1, 0))
    + facet_wrap(CHART, ncol=1, scales="free_y")
    + labs(x=SAMPLE_ID, y=VALUE, title="CNC Shaft Diameter Monitoring · spc-xbar-r · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, weight="bold", color=INK),
        strip_text=element_text(size=9, weight="bold", color=INK),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_spacing_y=0.05,
        axis_line=element_line(color=INK_SOFT, size=0.6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_rect(color=INK_SOFT, fill=None),
        strip_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
