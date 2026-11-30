"""anyplot.ai
funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_COLOR = "#D9D7D0" if THEME == "light" else "#3A3A36"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # Inside funnel (expected, within confidence limits)
OUTLIER = IMPRINT_PALETTE[4]  # Outside funnel — semantic anchor: potential bias / outlier

# Constants
INSIDE = "Inside funnel"  # within the pseudo 95% limits
OUTSIDE = "Outside funnel"  # beyond the pseudo 95% limits
Z_95 = 1.96  # two-sided 95% limit
NULL_EFFECT = 0  # no effect on the log odds ratio scale

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Log Odds Ratio"  # role: effect_size
STD_ERROR = "Standard Error"  # role: std_error
SAMPLE_SIZE = "Sample size"  # role: extra
WEIGHT = "Inverse-variance weight"  # role: extra
POSITION = "Classification"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
# Meta-analysis of 15 RCTs comparing drug vs placebo; effect sizes are log odds ratios, null effect at 0
df = pd.DataFrame(
    {
        STUDY: [
            "Adams 2015",
            "Baker 2016",
            "Chen 2016",
            "Davis 2017",
            "Evans 2017",
            "Foster 2018",
            "Garcia 2018",
            "Hughes 2019",
            "Ito 2019",
            "Jensen 2020",
            "Klein 2020",
            "Lee 2021",
            "Morgan 2021",
            "Nguyen 2022",
            "Olsen 2023",
        ],
        EFFECT: [0.42, 0.28, 0.65, -0.08, 0.52, 0.10, 0.38, 0.55, 0.30, 1.05, -0.15, 0.48, 0.33, 0.88, -0.05],
        STD_ERROR: [0.18, 0.22, 0.30, 0.25, 0.12, 0.35, 0.15, 0.28, 0.10, 0.32, 0.14, 0.20, 0.16, 0.30, 0.38],
        SAMPLE_SIZE: [120, 85, 48, 64, 280, 34, 180, 52, 410, 40, 205, 100, 160, 46, 28],
    }
)

# Plot: reads only df and the constants above
# Inverse-variance weights and pooled effect estimate
df[WEIGHT] = 1 / df[STD_ERROR] ** 2
pooled_effect = (df[EFFECT] * df[WEIGHT]).sum() / df[WEIGHT].sum()

# Classify studies: inside or outside the 95% funnel boundary
df[POSITION] = np.where((df[EFFECT] - pooled_effect).abs() <= Z_95 * df[STD_ERROR], INSIDE, OUTSIDE)

# Pseudo 95% confidence funnel boundary
se_max = df[STD_ERROR].max() * 1.13
se_range = np.linspace(0, se_max, 200)
funnel_upper = pooled_effect + Z_95 * se_range
funnel_lower = pooled_effect - Z_95 * se_range

funnel_df = pd.DataFrame(
    {"x": np.concatenate([funnel_lower, funnel_upper[::-1]]), "y": np.concatenate([se_range, se_range[::-1]])}
)

funnel_lines_df = pd.DataFrame(
    {
        "x": np.concatenate([funnel_lower, funnel_upper]),
        "y": np.concatenate([se_range, se_range]),
        "side": ["lower"] * len(se_range) + ["upper"] * len(se_range),
    }
)

# Pooled OR annotation (single-row data frame for geom_label)
annotation_df = pd.DataFrame(
    {
        "x": [pooled_effect + 0.1 * df[STD_ERROR].min()],
        "y": [0.12 * df[STD_ERROR].min()],
        "label": [f"Pooled OR = {np.exp(pooled_effect):.2f}"],
    }
)

# Top 3 highest-weight inside-funnel studies for labeling
inside_top = df[df[POSITION] == INSIDE].nlargest(3, WEIGHT)

# Label offset in data units: a share of the largest standard error
label_drop = -0.058 * df[STD_ERROR].max()

title = "funnel-meta-analysis · python · letsplot · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    # Funnel confidence region (shaded polygon)
    + geom_polygon(aes(x="x", y="y"), data=funnel_df, fill=BRAND, color=PAGE_BG, alpha=0.07)
    # Funnel boundary lines (95% CI dashed)
    + geom_line(
        aes(x="x", y="y", group="side"), data=funnel_lines_df, color=BRAND, size=0.8, linetype="dashed", alpha=0.5
    )
    # Null effect reference line
    + geom_vline(xintercept=NULL_EFFECT, color=INK_MUTED, size=0.6, linetype="dashed", alpha=0.7)
    # Pooled effect line
    + geom_vline(xintercept=pooled_effect, color=INK, size=1.1, alpha=0.85)
    # Study points — sized by inverse-variance weight, colored by classification
    + geom_point(
        aes(x=EFFECT, y=STD_ERROR, color=POSITION, size=WEIGHT),
        data=df,
        shape=16,
        alpha=0.88,
        tooltips=layer_tooltips()
        .title(f"@{{{STUDY}}}")
        .line(f"{EFFECT}|@{{{EFFECT}}}{{.3f}}")
        .line(f"{STD_ERROR}|@{{{STD_ERROR}}}{{.3f}}")
        .line(f"{SAMPLE_SIZE}|@{{{SAMPLE_SIZE}}}")
        .line(f"Status|@{{{POSITION}}}"),
    )
    + scale_color_manual(values={INSIDE: BRAND, OUTSIDE: OUTLIER}, name=POSITION)
    + scale_size(range=[2.0, 7.0], guide="none")
    # Top-weight inside-funnel study labels
    + geom_text(
        aes(x=EFFECT, y=STD_ERROR, label=STUDY),
        data=inside_top,
        color=INK_SOFT,
        size=3.2,
        nudge_y=label_drop,
        show_legend=False,
    )
    # Pooled OR annotation box
    + geom_label(
        aes(x="x", y="y", label="label"),
        data=annotation_df,
        color=INK,
        fill=ELEVATED_BG,
        size=3.5,
        fontface="bold",
        hjust=0,
        show_legend=False,
    )
    # Inverted y-axis: lower SE (higher precision) at the top
    + scale_y_reverse()
    + labs(x=EFFECT, y=f"{STD_ERROR} (precision ↑)", title=title)
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_title=element_text(size=title_size, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=GRID_COLOR, size=0.3),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.4),
        legend_position=[0.85, 0.82],
        legend_title=element_text(size=10, face="bold", color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
    )
)

# Outlier labels with filled background: right-align the labels of studies right of the pooled effect
# so they stay inside the canvas
for side, hjust in ((df[EFFECT] > pooled_effect, 1.1), (df[EFFECT] <= pooled_effect, -0.15)):
    outliers = df[(df[POSITION] == OUTSIDE) & side]
    if len(outliers):
        plot = plot + geom_label(
            aes(x=EFFECT, y=STD_ERROR, label=STUDY),
            data=outliers,
            color=OUTLIER,
            fill=ELEVATED_BG,
            size=3.2,
            nudge_y=label_drop,
            hjust=hjust,
            fontface="bold",
            show_legend=False,
        )

ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
