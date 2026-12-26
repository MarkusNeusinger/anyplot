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
NULL_EFFECT = 1.0  # no effect on the rate ratio scale
Z_95 = 1.96  # normal quantile of a 95% confidence interval
POOLED_LABEL = "Pooled estimate"
AXIS_TICKS = [0.2, 0.5, 1, 2]

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Rate ratio"  # role: effect_size
CI_LOWER = "CI lower"  # role: ci_lower
CI_UPPER = "CI upper"  # role: ci_upper
WEIGHT = "Weight (%)"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("meta_analysis.csv")
# Ten invented studies of roundabouts replacing traffic lights; the effect is the rate ratio of injury crashes
# (< 1 favours the roundabout); each weight is the study's share of the total inverse variance of its log interval
df = pd.DataFrame(
    {
        STUDY: [
            "Elsing 2021",
            "Bramford 2006",
            "Kelling 2013",
            "Hadleigh 2018",
            "Ormsby 2009",
            "Tavham 2016",
            "Wickton 2011",
            "Corby Green 2004",
            "Marlow 2019",
            "Pelham 2008",
        ],
        EFFECT: [0.27, 0.38, 0.45, 0.52, 0.58, 0.64, 0.71, 0.80, 0.93, 1.12],
        CI_LOWER: [0.18, 0.32, 0.33, 0.47, 0.46, 0.55, 0.65, 0.57, 0.82, 0.85],
        CI_UPPER: [0.39, 0.45, 0.61, 0.58, 0.74, 0.75, 0.78, 1.12, 1.06, 1.48],
    }
)
log_se = (np.log(df[CI_UPPER]) - np.log(df[CI_LOWER])) / (2 * Z_95)
df[WEIGHT] = 100 * (1 / log_se**2) / (1 / log_se**2).sum()

# Plot: reads only df and the constants above
studies = df.dropna(subset=[EFFECT, CI_LOWER, CI_UPPER]).sort_values(EFFECT).reset_index(drop=True)
studies["row"] = np.arange(len(studies), 0, -1)

# Pooled estimate: fixed-effect inverse-variance mean on the log scale
inv_var = 1 / ((np.log(studies[CI_UPPER]) - np.log(studies[CI_LOWER])) / (2 * Z_95)) ** 2
pooled_log = (inv_var * np.log(studies[EFFECT])).sum() / inv_var.sum()
pooled_se = 1 / np.sqrt(inv_var.sum())
pooled_effect = np.exp(pooled_log)
pooled_lower = np.exp(pooled_log - Z_95 * pooled_se)
pooled_upper = np.exp(pooled_log + Z_95 * pooled_se)

pooled_row = 0
diamond = pd.DataFrame(
    {
        "x": [pooled_lower, pooled_effect, pooled_upper, pooled_effect],
        "y": [pooled_row, pooled_row - 0.4, pooled_row, pooled_row + 0.4],
        STUDY: POOLED_LABEL,
        EFFECT: round(pooled_effect, 2),
        CI_LOWER: round(pooled_lower, 2),
        CI_UPPER: round(pooled_upper, 2),
    }
)


def hover(layer_data_title):
    return (
        layer_tooltips()
        .title(f"@{{{layer_data_title}}}")
        .line(f"Rate ratio|@{{{EFFECT}}}")
        .line(f"95% CI|@{{{CI_LOWER}}} to @{{{CI_UPPER}}}")
    )


plot = (
    ggplot()
    + geom_vline(xintercept=NULL_EFFECT, color=INK_SOFT, size=0.8, linetype="dashed")
    + geom_segment(
        aes(x=CI_LOWER, xend=CI_UPPER, y="row", yend="row"),
        data=studies,
        color=IMPRINT_PALETTE[0],
        size=1.0,
        tooltips="none",
    )
    + geom_point(
        aes(x=EFFECT, y="row", size=WEIGHT),
        data=studies,
        color=IMPRINT_PALETTE[0],
        shape=22,
        fill=IMPRINT_PALETTE[0],
        stroke=1,
        tooltips=hover(STUDY),
    )
    + geom_polygon(
        aes(x="x", y="y"), data=diamond, fill=ANYPLOT_NEUTRAL, color=ANYPLOT_NEUTRAL, size=0.5, tooltips=hover(STUDY)
    )
    + scale_size_area(max_size=9)
    + scale_x_log10(
        breaks=AXIS_TICKS,
        limits=[min(AXIS_TICKS + [studies[CI_LOWER].min()]), max(AXIS_TICKS + [studies[CI_UPPER].max()])],
    )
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
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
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
