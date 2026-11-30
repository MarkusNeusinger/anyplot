"""anyplot.ai
funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
Library: plotnine 0.15.5 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os
import sys

import numpy as np
import pandas as pd


# Work around naming conflict with plotnine.py script and plotnine package
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir in sys.path:
    sys.path.remove(script_dir)
if "" in sys.path:
    sys.path.remove("")
if "." in sys.path:
    sys.path.remove(".")

from plotnine import (  # noqa: E402
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_polygon,
    geom_vline,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_shape_manual,
    scale_size_continuous,
    scale_y_reverse,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — brand green for inside funnel, semantic red for outside/bias
BRAND = "#009E73"
OUTLIER_COLOR = "#AE3030"  # matte red — semantic anchor for bad/outlier/bias

# Column names
EFFECT = "Log Odds Ratio"  # role: effect_size
SE = "Standard Error"  # role: std_error
WEIGHT = "Weight"  # role: extra
REGION = "Region"  # role: extra
FUNNEL_X = "Effect"  # role: extra
FUNNEL_Y = "SE"  # role: extra
FUNNEL_SIDE = "Side"  # role: extra

# Data: 15 RCTs comparing drug vs placebo (log odds ratios)
np.random.seed(42)
true_effect = 0.3
std_errors = np.concatenate(
    [np.random.uniform(0.05, 0.15, 5), np.random.uniform(0.15, 0.30, 5), np.random.uniform(0.30, 0.50, 5)]
)
effect_sizes = true_effect + np.random.normal(0, std_errors)
# Publication bias: imprecise studies shift toward positive effects
bias_mask = std_errors > 0.35
effect_sizes[bias_mask] += np.random.uniform(0.04, 0.12, bias_mask.sum())
df = pd.DataFrame({EFFECT: np.clip(effect_sizes, -0.55, 0.78), SE: std_errors})

# Plot
# Derived from df: weights, pooled effect, funnel region of each study
inv_var = 1 / df[SE] ** 2
df[WEIGHT] = inv_var / inv_var.max()
summary_effect = float(np.average(df[EFFECT], weights=inv_var))
outside = (df[EFFECT] - summary_effect).abs() > 1.96 * df[SE]
region_levels = ["Inside funnel", "Outside funnel"]
df[REGION] = pd.Categorical(np.where(outside, region_levels[1], region_levels[0]), categories=region_levels)

# Funnel boundary lines (pseudo 95% CI around the pooled effect) and shaded interior
se_max = df[SE].max() * 1.1
se_range = np.linspace(0, se_max, 200)
funnel_lines = pd.DataFrame(
    {
        FUNNEL_X: np.concatenate([summary_effect - 1.96 * se_range, summary_effect + 1.96 * se_range]),
        FUNNEL_Y: np.concatenate([se_range, se_range]),
        FUNNEL_SIDE: ["lower"] * len(se_range) + ["upper"] * len(se_range),
    }
)
funnel_poly = pd.DataFrame(
    {
        FUNNEL_X: [summary_effect, summary_effect - 1.96 * se_max, summary_effect + 1.96 * se_max],
        FUNNEL_Y: [0.0, se_max, se_max],
    }
)
fill_alpha = 0.08 if THEME == "light" else 0.12
label_y = se_max * 0.12
x_half = 1.96 * se_max
x_pad = x_half * 0.03

title = "funnel-meta-analysis · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    + geom_polygon(funnel_poly, aes(x=FUNNEL_X, y=FUNNEL_Y), fill=BRAND, alpha=fill_alpha)
    + geom_line(
        funnel_lines, aes(x=FUNNEL_X, y=FUNNEL_Y, group=FUNNEL_SIDE), color=INK_SOFT, linetype="dashed", size=0.7
    )
    + geom_vline(xintercept=summary_effect, color=BRAND, size=1.2)
    + geom_vline(xintercept=0, color=INK_MUTED, linetype="dashed", size=0.9)
    + geom_point(df, aes(x=EFFECT, y=SE, size=WEIGHT, color=REGION, shape=REGION), alpha=0.85, stroke=0.3)
    + scale_size_continuous(range=(2.5, 8), guide=None)
    + scale_color_manual(values=dict(zip(region_levels, [BRAND, OUTLIER_COLOR], strict=True)), name="")
    + scale_shape_manual(values=dict(zip(region_levels, ["o", "^"], strict=True)), name="")
    + guides(color=guide_legend(override_aes={"shape": ["o", "^"]}), shape=False)
    + annotate(
        "text",
        x=summary_effect + x_half * 0.5,
        y=se_max * 0.2,
        label="Asymmetry suggests\npublication bias",
        size=11,
        color=OUTLIER_COLOR,
        fontstyle="italic",
        ha="center",
    )
    + annotate(
        "text",
        x=summary_effect + x_pad,
        y=-se_max * 0.01,
        label=f"Pooled effect = {summary_effect:.2f}",
        size=10,
        color=BRAND,
        ha="left",
        va="center",
    )
    + annotate("text", x=-x_pad, y=label_y * 0.3, label="Null", size=10, color=INK_MUTED, ha="right", va="top")
    + scale_y_reverse(limits=(se_max, -se_max * 0.04))
    + coord_cartesian(xlim=(summary_effect - x_half, summary_effect + x_half))
    + labs(x=EFFECT, y=SE, color="", title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
        legend_position=(0.12, 0.12),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
