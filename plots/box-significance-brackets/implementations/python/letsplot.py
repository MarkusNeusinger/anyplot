""" anyplot.ai
box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 83/100 | Created: 2026-12-23
"""

import os
from itertools import combinations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_boxplot,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from scipy import stats


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
STAR_LEVELS = [(0.001, "***"), (0.01, "**"), (0.05, "*")]  # P thresholds, strictest first
CORRECTION = "holm"

# Columns: set these to your table's column names
METHOD = "Teaching method"  # role: group
SCORE = "Final exam score (points)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("exam_scores.csv")
np.random.seed(42)
course_sections = {
    "Traditional lecture": (64, 9, 24),
    "Flipped classroom": (71, 8, 22),
    "Peer instruction": (74, 7, 25),
    "Online self-paced": (62, 11, 20),
}
df = pd.concat(
    [
        pd.DataFrame({METHOD: name, SCORE: np.round(np.random.normal(mean, sd, n), 1)})
        for name, (mean, sd, n) in course_sections.items()
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
plot_df = df.dropna(subset=[METHOD, SCORE]).copy()
groups = list(pd.unique(plot_df[METHOD]))
position = {g: i for i, g in enumerate(groups)}
plot_df["_pos"] = plot_df[METHOD].map(position).astype(float)
samples = {g: plot_df.loc[plot_df[METHOD] == g, SCORE].to_numpy(dtype=float) for g in groups}

# t tests with the standard deviation pooled over all groups, corrected over every tested pair
resid_df = sum(len(v) - 1 for v in samples.values())
pooled_sd = np.sqrt(sum(((v - v.mean()) ** 2).sum() for v in samples.values()) / resid_df)
pairs = list(combinations(groups, 2))
raw_p = []
for a, b in pairs:
    se = pooled_sd * np.sqrt(1 / len(samples[a]) + 1 / len(samples[b]))
    t_stat = (samples[a].mean() - samples[b].mean()) / se
    raw_p.append(2 * stats.t.sf(abs(t_stat), resid_df))
adj_p = sm.stats.multipletests(raw_p, method=CORRECTION)[1] if raw_p else []

# Bracket levels: each bracket clears the data of every group it spans and every bracket below it
span = plot_df[SCORE].max() - plot_df[SCORE].min()
gap = 0.06 * span
step = 0.075 * span
tick = 0.02 * span
group_top = {g: np.nanmax(v) for g, v in samples.items()}
placed = []
brackets = []
for (a, b), p in sorted(zip(pairs, adj_p, strict=True), key=lambda item: position[item[0][1]] - position[item[0][0]]):
    lo, hi = sorted((position[a], position[b]))
    floor = max(group_top[g] for g in groups[lo : hi + 1]) + gap
    for p_lo, p_hi, p_y in placed:
        if p_lo <= hi and lo <= p_hi:
            floor = max(floor, p_y + step)
    placed.append((lo, hi, floor))
    stars = next((mark for limit, mark in STAR_LEVELS if p <= limit), "ns")
    brackets.append({"x": lo, "xend": hi, "y": floor, "label": stars, "p": p})
bracket_df = pd.DataFrame(brackets, columns=["x", "xend", "y", "label", "p"])
bracket_df["x_mid"] = (bracket_df["x"] + bracket_df["xend"]) / 2
bracket_df["y_tick"] = bracket_df["y"] - tick
bracket_df["y_label"] = bracket_df["y"] + 0.012 * span
tick_df = pd.concat(
    [bracket_df.assign(x_at=bracket_df["x"]), bracket_df.assign(x_at=bracket_df["xend"])], ignore_index=True
)

y_low = plot_df[SCORE].min() - 0.05 * span
y_high = max(bracket_df["y"].max() if len(bracket_df) else -np.inf, plot_df[SCORE].max()) + 0.06 * span

title = "Exam Scores by Teaching Method · box-significance-brackets · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title)))
star_note = ", ".join(f"{mark} P ≤ {limit:g}" for limit, mark in reversed(STAR_LEVELS))
caption = (
    f"Two-sided t tests with the standard deviation pooled over all {len(groups)} groups, "
    f"Holm-corrected over all {len(pairs)} pairwise comparisons.\n{star_note}, ns P > {STAR_LEVELS[-1][0]:g}"
)

plot = (
    ggplot(plot_df, aes(x="_pos", y=SCORE))
    + geom_boxplot(
        aes(group=METHOD, fill=METHOD),
        width=0.55,
        alpha=0.85,
        color=INK_SOFT,
        size=0.9,
        outlier_size=1.6,
        outlier_color=INK_SOFT,
        whisker_width=0.35,
        tooltips="none",
    )
    + geom_segment(aes(x="x", y="y", xend="xend", yend="y"), data=bracket_df, color=INK, size=1.0, inherit_aes=False)
    + geom_segment(
        aes(x="x_at", y="y", xend="x_at", yend="y_tick"), data=tick_df, color=INK, size=1.0, inherit_aes=False
    )
    + geom_text(
        aes(x="x_mid", y="y_label", label="label"), data=bracket_df, color=INK, size=7, vjust=0, inherit_aes=False
    )
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(breaks=list(range(len(groups))), labels=groups, limits=[-0.6, len(groups) - 0.4])
    + scale_y_continuous(limits=[y_low, y_high])
    + labs(title=title, x=METHOD, y=SCORE, caption=caption)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        plot_caption=element_text(color=INK_MUTED, size=9),
        legend_position="none",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
