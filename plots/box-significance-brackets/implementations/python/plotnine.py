""" anyplot.ai
box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os
from itertools import combinations

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_boxplot,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy import stats


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Constants
def format_p(p):
    """P-value label: three decimals, a tiny value as P < 0.001."""
    return "P < 0.001" if p < 0.001 else f"P = {p:.3f}"


# Columns: set these to your table's column names
PROMOTION = "Promotion type"  # role: group
WEEKLY_SALES = "Weekly sales per store (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("promotion_trial.csv")
np.random.seed(42)
promotions = ["No promotion", "Price discount", "Bundle offer", "Loyalty points"]
mean_sales = [48.0, 54.5, 51.0, 49.5]
weeks = 20
sales = np.concatenate([np.random.normal(mu, 5.5, weeks) for mu in mean_sales])
sales[weeks + 3] = 72.4  # a holiday week in one discount store
df = pd.DataFrame({PROMOTION: np.repeat(promotions, weeks), WEEKLY_SALES: sales.round(1)})

# Plot: reads only df and the constants above
groups = df[PROMOTION].dropna().unique().tolist()
values = df.dropna(subset=[PROMOTION, WEEKLY_SALES])
samples = {g: values.loc[values[PROMOTION] == g, WEEKLY_SALES].to_numpy() for g in groups}

# Pairwise t tests with the standard deviation pooled over all groups, Benjamini-Hochberg across every pair
residual_df = sum(len(s) for s in samples.values()) - len(groups)
pooled_sd = np.sqrt(sum(((s - s.mean()) ** 2).sum() for s in samples.values()) / residual_df)
pairs = list(combinations(range(len(groups)), 2))
raw_p = [
    2
    * stats.t.sf(
        abs(samples[groups[a]].mean() - samples[groups[b]].mean())
        / (pooled_sd * np.sqrt(1 / len(samples[groups[a]]) + 1 / len(samples[groups[b]]))),
        residual_df,
    )
    for a, b in pairs
]
adjusted_p = stats.false_discovery_control(raw_p, method="bh") if raw_p else []

# Brackets drawn: every group against the first (reference) group, shortest span lowest
drawn = sorted([(a, b, p) for (a, b), p in zip(pairs, adjusted_p, strict=True) if a == 0], key=lambda d: d[1] - d[0])
data_min, data_max = values[WEEKLY_SALES].min(), values[WEEKLY_SALES].max()
step = (data_max - data_min) * 0.09
tick = step * 0.22
brackets = pd.DataFrame(
    [
        {"x1": a + 1, "x2": b + 1, "y": data_max + step * (level + 0.7), "label": format_p(p)}
        for level, (a, b, p) in enumerate(drawn)
    ],
    columns=["x1", "x2", "y", "label"],
)
brackets["xmid"] = (brackets["x1"] + brackets["x2"]) / 2
brackets["ytick"] = brackets["y"] - tick
brackets["ylabel"] = brackets["y"] + tick * 0.6
y_top = data_max + step * (len(drawn) + 0.6)

caption = (
    f"Two-sided t tests with the standard deviation pooled over all {len(groups)} groups; "
    f"P-values Benjamini-Hochberg corrected across all {len(pairs)} pairs.\n"
    f"Brackets compare each group with {groups[0]}."
)
title = "box-significance-brackets · python · plotnine · anyplot.ai"

plot = (
    ggplot(values, aes(x=PROMOTION, y=WEEKLY_SALES, fill=PROMOTION))
    + geom_boxplot(
        width=0.55,
        alpha=0.85,
        color=INK_SOFT,
        size=0.6,
        outlier_size=2.2,
        outlier_color=INK_SOFT,
        outlier_alpha=0.9,
        show_legend=False,
    )
    + geom_segment(brackets, aes(x="x1", xend="x2", y="y", yend="y"), inherit_aes=False, color=INK, size=0.6)
    + geom_segment(brackets, aes(x="x1", xend="x1", y="y", yend="ytick"), inherit_aes=False, color=INK, size=0.6)
    + geom_segment(brackets, aes(x="x2", xend="x2", y="y", yend="ytick"), inherit_aes=False, color=INK, size=0.6)
    + geom_text(brackets, aes(x="xmid", y="ylabel", label="label"), inherit_aes=False, color=INK, size=8.5, va="bottom")
    + scale_x_discrete(limits=groups)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_y_continuous(limits=(data_min - step * 0.3, y_top), expand=(0, 0))
    + labs(title=title, caption=caption)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_title=element_text(size=12, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_caption=element_text(size=7.5, color=INK_SOFT, ha="left"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
