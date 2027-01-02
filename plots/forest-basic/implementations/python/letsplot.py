"""anyplot.ai
forest-basic: Meta-Analysis Forest Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-09
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
ANYPLOT_NEUTRAL = INK  # pooled total, theme-adaptive

# Imprint palette: studies take position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NULL_EFFECT = 1.0  # a rate ratio of 1 means no effect
Z_95 = 1.96  # normal quantile of a 95% confidence interval
POOLED_LABEL = "Pooled estimate"
AXIS_MARGIN = 1.07  # room beyond the outermost interval bounds on the log axis
TICKS = [0.2, 0.5, 1.0]
MIN_MARKER_SHARE = 0.25  # lightest studies are drawn no smaller than this share of the heaviest marker area

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Rate ratio"  # role: effect_size
CI_LOWER = "CI lower"  # role: ci_lower
CI_UPPER = "CI upper"  # role: ci_upper
WEIGHT = "Weight (%)"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("meta_analysis.csv")
# Ten invented studies of injury crashes after replacing traffic lights with roundabouts;
# the effect is the rate ratio of injury crashes (< 1 means fewer crashes at roundabouts)
df = pd.DataFrame(
    {
        STUDY: [
            "Tarnwick 2021",
            "Ostermoor 2006",
            "Velmarsh 2012",
            "Quillbrook 2017",
            "Draymere 2009",
            "Halvorden 2014",
            "Brindlemoor 2019",
            "Kelmstead 2010",
            "Wexmoor 2015",
            "Pellagrove 2023",
        ],
        EFFECT: [0.27, 0.35, 0.41, 0.49, 0.58, 0.66, 0.74, 0.86, 0.97, 1.12],
        CI_LOWER: [0.18, 0.18, 0.34, 0.29, 0.41, 0.55, 0.37, 0.65, 0.56, 0.76],
        CI_UPPER: [0.40, 0.67, 0.50, 0.82, 0.83, 0.79, 1.50, 1.13, 1.68, 1.66],
    }
)
# Inverse-variance weights in percent, from the interval widths on the log scale
log_se = (np.log(df[CI_UPPER]) - np.log(df[CI_LOWER])) / (2 * Z_95)
df[WEIGHT] = (100 * (1 / log_se**2) / (1 / log_se**2).sum()).round(1)

# Plot: reads only df and the constants above
studies = df.dropna(subset=[EFFECT, CI_LOWER, CI_UPPER]).sort_values(EFFECT).reset_index(drop=True)
studies["row"] = np.arange(len(studies), 0, -1)
studies["marker_area"] = np.maximum(studies[WEIGHT], MIN_MARKER_SHARE * studies[WEIGHT].max())

# Pooled estimate: fixed-effect inverse-variance mean of the log ratios
study_se = (np.log(studies[CI_UPPER]) - np.log(studies[CI_LOWER])) / (2 * Z_95)
inv_var = 1 / study_se**2
pooled_log = np.average(np.log(studies[EFFECT]), weights=inv_var)
pooled_se = 1 / np.sqrt(inv_var.sum())
pooled_effect = np.exp(pooled_log)
pooled_lower = np.exp(pooled_log - Z_95 * pooled_se)
pooled_upper = np.exp(pooled_log + Z_95 * pooled_se)

pooled_row = 0
diamond = pd.DataFrame(
    {
        "x": [pooled_lower, pooled_effect, pooled_upper, pooled_effect],
        "y": [pooled_row, pooled_row - 0.4, pooled_row, pooled_row + 0.4],
    }
)
diamond[STUDY] = POOLED_LABEL
diamond[EFFECT] = pooled_effect
diamond[CI_LOWER] = pooled_lower
diamond[CI_UPPER] = pooled_upper

x_limits = [studies[CI_LOWER].min() / AXIS_MARGIN, studies[CI_UPPER].max() * AXIS_MARGIN]

study_tooltips = (
    layer_tooltips()
    .title(f"@{{{STUDY}}}")
    .line(f"{EFFECT}|@{{{EFFECT}}}")
    .line(f"{CI_LOWER}|@{{{CI_LOWER}}}")
    .line(f"{CI_UPPER}|@{{{CI_UPPER}}}")
    .line(f"{WEIGHT}|@{{{WEIGHT}}}")
)
pooled_tooltips = (
    layer_tooltips()
    .title(f"@{{{STUDY}}}")
    .line(f"{EFFECT}|@{{{EFFECT}}}")
    .line(f"{CI_LOWER}|@{{{CI_LOWER}}}")
    .line(f"{CI_UPPER}|@{{{CI_UPPER}}}")
)

plot = (
    ggplot()
    + geom_vline(xintercept=NULL_EFFECT, color=INK_SOFT, size=0.8, linetype="dashed", tooltips="none")
    + geom_segment(
        aes(x=CI_LOWER, xend=CI_UPPER, y="row", yend="row"), data=studies, color=IMPRINT_PALETTE[0], size=0.8
    )
    + geom_point(
        aes(x=EFFECT, y="row", size="marker_area"),
        data=studies,
        color=IMPRINT_PALETTE[0],
        shape=15,
        tooltips=study_tooltips,
    )
    + geom_polygon(
        aes(x="x", y="y"), data=diamond, fill=ANYPLOT_NEUTRAL, color=ANYPLOT_NEUTRAL, size=0.5, tooltips=pooled_tooltips
    )
    + scale_size_area(max_size=10)
    + scale_x_log10(breaks=TICKS, labels=[f"{t:g}" for t in TICKS], limits=x_limits, expand=[0, 0])
    + scale_y_continuous(
        breaks=studies["row"].tolist() + [pooled_row],
        labels=studies[STUDY].astype(str).tolist() + [POOLED_LABEL],
        limits=[pooled_row - 0.6, len(studies) + 0.6],
    )
    + labs(
        x="Rate ratio of injury crashes (95% CI)",
        y="",
        title="Crashes at Roundabouts · forest-basic · python · letsplot · anyplot.ai",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title_x=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        axis_line_x=element_line(color=INK_SOFT),
        axis_tooltip=element_blank(),
        panel_grid_major_x=element_line(color=GRID, size=0.3),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        legend_position="none",
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
