"""anyplot.ai
volcano-basic: Volcano Plot for Statistical Significance
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_point,
    geom_text,
    geom_vline,
    ggplot,
    labs,
    scale_alpha_manual,
    scale_color_manual,
    theme,
    theme_minimal,
)
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # neutral anchor for the non-significant mass

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
P_THRESHOLD = 0.05  # significance cutoff on the raw p-value
FC_THRESHOLD = 1.0  # log2 fold change cutoff (2-fold change)
N_LABELS = 3  # top significant species named per direction
LABEL_ROW_GAP = 0.9  # minimum -log10 p distance between two names, so no name runs into another
DOWN, NEUTRAL, UP = "Decreased", "Not significant", "Increased"
TITLE = "Gut Microbes on a Fiber-Rich Diet · volcano-basic · python · plotnine · anyplot.ai"
TITLE_SIZE = max(8, round(12 * 67 / len(TITLE)))  # shrink from 12 pt with the title length

# Columns: set these to your table's column names
LOG2FC = "Log2 fold change (fiber-rich vs. usual diet)"  # role: log2_fold_change
NEGLOGP = "-Log10(p-value)"  # role: neg_log10_pvalue
SPECIES = "Species"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("diet_results.csv")
rng = np.random.default_rng(49)
n_species = 1100
responds = rng.random(n_species) < 0.12  # a small share of species shifts with the diet
effect = np.where(responds, rng.normal(-0.15, 1.0, n_species), rng.normal(0, 0.15, n_species))
std_error = rng.lognormal(np.log(0.55), 0.3, n_species)
fold_change = effect + rng.normal(0, 1, n_species) * std_error
p_values = 2 * stats.norm.sf(np.abs(fold_change / std_error))  # raw two-sided p-values
df = pd.DataFrame(
    {
        LOG2FC: fold_change,
        NEGLOGP: -np.log10(p_values),
        SPECIES: [f"SP_{i:04d}" for i in rng.permutation(n_species) + 1],
    }
)

# Plot: reads only df and the constants above
p_cutoff = -np.log10(P_THRESHOLD)
significant = df[NEGLOGP] > p_cutoff
status = np.select(
    [significant & (df[LOG2FC] > FC_THRESHOLD), significant & (df[LOG2FC] < -FC_THRESHOLD)], [UP, DOWN], NEUTRAL
)
df["Significance"] = pd.Categorical(status, categories=[DOWN, NEUTRAL, UP])


def top_names(rows):
    """Highest species of one direction whose names sit at least LABEL_ROW_GAP apart vertically."""
    picked = []
    for idx, row in rows.sort_values(NEGLOGP, ascending=False).iterrows():
        if all(abs(row[NEGLOGP] - rows.loc[i, NEGLOGP]) >= LABEL_ROW_GAP for i in picked):
            picked.append(idx)
        if len(picked) == N_LABELS:
            break
    return rows.loc[picked]


top_up = top_names(df[df["Significance"] == UP])
top_down = top_names(df[df["Significance"] == DOWN])
label_gap = df[LOG2FC].abs().max() * 0.02  # horizontal gap between a point and its name

plot = (
    ggplot(df, aes(x=LOG2FC, y=NEGLOGP, color="Significance", alpha="Significance"))
    + geom_point(size=1.8)
    + geom_hline(yintercept=p_cutoff, linetype="dashed", color=INK_SOFT, size=0.5)
    + geom_vline(xintercept=-FC_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.5)
    + geom_vline(xintercept=FC_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.5)
    + geom_text(
        data=top_up, mapping=aes(label=SPECIES), size=8, ha="left", nudge_x=label_gap, color=INK, show_legend=False
    )
    + geom_text(
        data=top_down, mapping=aes(label=SPECIES), size=8, ha="left", nudge_x=label_gap, color=INK, show_legend=False
    )
    + scale_color_manual(values=[IMPRINT_PALETTE[2], MUTED, IMPRINT_PALETTE[4]], limits=[DOWN, NEUTRAL, UP])
    + scale_alpha_manual(values=[0.9, 0.5, 0.9], limits=[DOWN, NEUTRAL, UP])  # colored points stronger than gray
    + labs(title=TITLE, color="Significance", alpha="Significance")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=TITLE_SIZE, color=INK),
        text=element_text(size=7),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
