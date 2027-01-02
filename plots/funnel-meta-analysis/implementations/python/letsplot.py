"""anyplot.ai
funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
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
BRAND = "#009E73"  # Inside funnel (expected, within confidence limits)
OUTLIER = "#AE3030"  # Outside funnel — semantic anchor: potential bias / outlier

# Constants
Z_95 = 1.96  # pseudo 95% confidence limit multiplier
NULL_EFFECT = 0.0  # null effect of a log odds ratio

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Log odds ratio"  # role: effect_size
SE = "Standard error"  # role: std_error
N = "Sample size"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
# Meta-analysis of 15 RCTs comparing drug vs placebo; effect sizes are log odds ratios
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
        SE: [0.18, 0.22, 0.30, 0.25, 0.12, 0.35, 0.15, 0.28, 0.10, 0.32, 0.14, 0.20, 0.16, 0.30, 0.38],
        N: [120, 85, 48, 64, 280, 34, 180, 52, 410, 40, 205, 100, 160, 46, 28],
    }
)

# Plot
WEIGHT = "Weight (1/SE\u00b2)"
POSITION = "Classification"
INSIDE, OUTSIDE = "Inside funnel", "Outside funnel"

# Inverse-variance weights and pooled effect estimate
df[WEIGHT] = 1 / df[SE] ** 2
pooled_effect = (df[EFFECT] * df[WEIGHT]).sum() / df[WEIGHT].sum()

# Classify studies: inside or outside the 95% funnel boundary
inside = (df[EFFECT] >= pooled_effect - Z_95 * df[SE]) & (df[EFFECT] <= pooled_effect + Z_95 * df[SE])
df[POSITION] = np.where(inside, INSIDE, OUTSIDE)

# Pseudo 95% confidence funnel boundary
se_max = df[SE].max() + 0.05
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

# Pooled OR annotation (single-row data frame for geom_label), placed just right of the pooled line at the apex
effect_span = df[EFFECT].max() - df[EFFECT].min()
annotation_df = pd.DataFrame(
    {
        "x": [pooled_effect + 0.035 * effect_span],
        "y": [0.12 * df[SE].min()],
        "label": [f"Pooled OR = {np.exp(pooled_effect):.2f}"],
    }
)

# Null-effect label at the upper end of the dashed line, left of it
null_df = pd.DataFrame({"x": [NULL_EFFECT], "y": [annotation_df["y"][0]], "label": ["No effect (0)"]})

# Study names stand beside their own point, at the same height
label_gap = 0.02 * effect_span
LABEL_SIZE = 5
outliers = df[df[POSITION] == OUTSIDE]
outliers_right = outliers[outliers[EFFECT] > pooled_effect]
outliers_left = outliers[outliers[EFFECT] <= pooled_effect]

# Inside-funnel names go on the side with more room before the pooled line or a funnel limit
inside_top = df[df[POSITION] == INSIDE].nlargest(3, WEIGHT)
half_width = Z_95 * inside_top[SE]
lower_wall = np.where(inside_top[EFFECT] > pooled_effect, pooled_effect, pooled_effect - half_width)
lower_wall = np.maximum(lower_wall, pooled_effect - half_width)
upper_wall = np.where(inside_top[EFFECT] < pooled_effect, pooled_effect, pooled_effect + half_width)
upper_wall = np.minimum(upper_wall, pooled_effect + half_width)
goes_right = (upper_wall - inside_top[EFFECT]) > (inside_top[EFFECT] - lower_wall)
inside_right = inside_top[goes_right.to_numpy()]
inside_left = inside_top[~goes_right.to_numpy()]

title = "funnel-meta-analysis · python · letsplot · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    # Funnel confidence region (shaded polygon)
    + geom_polygon(aes(x="x", y="y"), data=funnel_df, fill=BRAND, alpha=0.07, size=0)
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
        aes(x=EFFECT, y=SE, color=POSITION, size=WEIGHT),
        data=df,
        shape=16,
        alpha=0.88,
        tooltips=layer_tooltips()
        .title(f"@{{{STUDY}}}")
        .line(f"Effect (log OR)|@{{{EFFECT}}}{{.3f}}")
        .line(f"Std. error|@{{{SE}}}{{.3f}}")
        .line(f"Sample size|@{{{N}}}")
        .line(f"Status|@{{{POSITION}}}"),
    )
    + scale_color_manual(values={INSIDE: BRAND, OUTSIDE: OUTLIER}, name=POSITION)
    + scale_size(range=[2.0, 7.0], name=WEIGHT)
    + guides(size=guide_legend(override_aes={"color": INK}))
    # Outlier labels beside their point, on the side away from the funnel
    + geom_label(
        aes(x=EFFECT, y=SE, label=STUDY),
        data=outliers_right,
        color=OUTLIER,
        fill=ELEVATED_BG,
        size=LABEL_SIZE,
        nudge_x=label_gap,
        hjust=0,
        fontface="bold",
        show_legend=False,
    )
    + geom_label(
        aes(x=EFFECT, y=SE, label=STUDY),
        data=outliers_left,
        color=OUTLIER,
        fill=ELEVATED_BG,
        size=LABEL_SIZE,
        nudge_x=-label_gap,
        hjust=1,
        fontface="bold",
        show_legend=False,
    )
    # Top-weight inside-funnel study labels, on the side free of the pooled line and the funnel limits
    + geom_text(
        aes(x=EFFECT, y=SE, label=STUDY),
        data=inside_right,
        color=INK_SOFT,
        size=LABEL_SIZE,
        nudge_x=label_gap,
        hjust=0,
        show_legend=False,
    )
    + geom_text(
        aes(x=EFFECT, y=SE, label=STUDY),
        data=inside_left,
        color=INK_SOFT,
        size=LABEL_SIZE,
        nudge_x=-label_gap,
        hjust=1,
        show_legend=False,
    )
    # Null effect label
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=null_df,
        color=INK_MUTED,
        size=LABEL_SIZE,
        nudge_x=-label_gap,
        hjust=1,
        show_legend=False,
    )
    # Pooled OR annotation box
    + geom_label(
        aes(x="x", y="y", label="label"),
        data=annotation_df,
        color=INK,
        fill=ELEVATED_BG,
        size=LABEL_SIZE,
        fontface="bold",
        hjust=0,
        show_legend=False,
    )
    # Inverted y-axis: lower SE (higher precision) at the top
    + scale_y_reverse()
    + labs(x=EFFECT, y=f"{SE} (precision ↑)", title=title)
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
        legend_position=[0.9, 0.6],
        legend_title=element_text(size=10, face="bold", color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
    )
)

ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
