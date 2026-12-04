"""anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_label,
    geom_point,
    geom_segment,
    geom_smooth,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic: green = gain/up-regulated, red = loss/down-regulated
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]  # brand green (growth/gain)
DOWN_COLOR = IMPRINT_PALETTE[4]  # matte red (loss/error)
ANYPLOT_AMBER = "#DDCC77"  # caution anchor — LOESS bias indicator

# Constants
FC_THRESHOLD = 1.0  # log2 fold change of 2-fold, the spec's dashed lines
N_LABELLED = 4  # strongest genes named per direction

# Columns: set these to your table's column names
MEAN_EXPR = "Mean Expression (A)"  # role: mean_expression
LOG_FC = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant"  # role: significant
GENE = "Gene"  # role: gene_name
LABEL_X = "label_x"  # role: extra
LABEL_Y = "label_y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("de_results.csv")
np.random.seed(42)
n_genes = 15000
mean_expression = np.random.uniform(0.5, 15, n_genes)

# Expression-dependent variance creates the funnel shape (wider spread at low expression)
log_fold_change = np.random.normal(0, 0.3, n_genes)
log_fold_change += np.random.normal(0, 0.4 * np.exp(-0.3 * mean_expression))

# Differentially expressed genes, only among moderately expressed genes; their fold changes
# thin out with distance from the threshold, as in real DE results
n_up, n_down = 420, 380
eligible = np.where(mean_expression > 2)[0]
up_idx = np.random.choice(eligible, n_up, replace=False)
down_idx = np.random.choice(np.setdiff1d(eligible, up_idx), n_down, replace=False)
log_fold_change[up_idx] = 1.2 + np.random.exponential(0.6, n_up)
log_fold_change[down_idx] = -1.2 - np.random.exponential(0.6, n_down)

significant = np.zeros(n_genes, dtype=bool)
significant[up_idx] = True
significant[down_idx] = True

gene_name = np.full(n_genes, "", dtype=object)
real_names_up = ["FOXM1", "CDK1", "MYC", "EGFR"]
real_names_down = ["CDKN1A", "RB1", "BRCA2", "TP53"]
gene_name[up_idx[np.argsort(log_fold_change[up_idx])[-4:]]] = real_names_up
gene_name[down_idx[np.argsort(log_fold_change[down_idx])[:4]]] = real_names_down

df = pd.DataFrame(
    {MEAN_EXPR: mean_expression.round(3), LOG_FC: log_fold_change.round(3), SIGNIFICANT: significant, GENE: gene_name}
)

# Plot: reads only df and the constants above
UP, DOWN, REST = "Up-regulated", "Down-regulated", "Not significant"
REGULATION = "Regulation"
is_sig = df[SIGNIFICANT].fillna(False).astype(bool)
df[REGULATION] = np.where(~is_sig, REST, np.where(df[LOG_FC] > 0, UP, DOWN))
df_rest = df[~is_sig]
df_sig = df[is_sig]

# Named genes: label placed off the point, joined by a leader; the mark itself stays at its data value
df_labels = df[df[GENE] != ""].copy()
direction = np.sign(df_labels[LOG_FC])
span_x = df[MEAN_EXPR].max() - df[MEAN_EXPR].min()
span_y = df[LOG_FC].max() - df[LOG_FC].min()
step = pd.Series(np.arange(len(df_labels)) % N_LABELLED, index=df_labels.index)
df_labels[LABEL_X] = df_labels[MEAN_EXPR] + span_x * 0.05 * np.where(step % 2 == 0, -1, 1)
df_labels[LABEL_Y] = df_labels[LOG_FC] + direction * span_y * (0.05 + 0.025 * step)

# Direct labels for the reference lines and the LOESS curve, in the margin right of the data
x_max = df[MEAN_EXPR].max()
x_label = x_max + span_x * 0.015
df_notes = pd.DataFrame(
    {
        "x": [x_label] * 4,
        "y": [FC_THRESHOLD + 0.45, -FC_THRESHOLD - 0.45, 0.45, -0.45],
        "text": ["M = +1 (2-fold)", "M = −1 (2-fold)", "LOESS fit", "M = 0 (no change)"],
    }
)

plot = (
    ggplot(df, aes(x=MEAN_EXPR, y=LOG_FC))
    + geom_hline(yintercept=0, color=INK, size=0.8)
    + geom_hline(yintercept=FC_THRESHOLD, color=INK_SOFT, size=0.5, linetype="dashed")
    + geom_hline(yintercept=-FC_THRESHOLD, color=INK_SOFT, size=0.5, linetype="dashed")
    + geom_point(aes(color=REGULATION), data=df_rest, size=1.0, alpha=0.20)
    + geom_point(
        aes(color=REGULATION),
        data=df_sig,
        size=2.5,
        alpha=0.70,
        tooltips=layer_tooltips()
        .line(f"@{{{REGULATION}}}")
        .line(f"Mean expr: @{{{MEAN_EXPR}}}")
        .line(f"Log₂FC: @{{{LOG_FC}}}"),
    )
    + geom_smooth(color=ANYPLOT_AMBER, size=1.5, se=False, method="loess", span=0.3)
    + geom_segment(
        aes(x=MEAN_EXPR, y=LOG_FC, xend=LABEL_X, yend=LABEL_Y, color=REGULATION),
        data=df_labels,
        size=0.5,
        linetype="dotted",
        show_legend=False,
    )
    + geom_label(
        aes(x=LABEL_X, y=LABEL_Y, label=GENE),
        data=df_labels,
        color=INK,
        size=4,
        fill=ELEVATED_BG,
        alpha=0.90,
        label_padding=0.3,
        label_r=0.2,
        label_size=0.5,
    )
    + geom_text(aes(x="x", y="y", label="text"), data=df_notes, color=INK_SOFT, size=4, hjust="left")
    + scale_color_manual(values={UP: UP_COLOR, DOWN: DOWN_COLOR, REST: MUTED}, breaks=[UP, DOWN, REST])
    + labs(
        x=MEAN_EXPR, y=LOG_FC, title="ma-differential-expression · python · letsplot · anyplot.ai", color="Regulation"
    )
    + coord_cartesian(xlim=[0, x_max + span_x * 0.2])
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(color=INK, size=16),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=10),
        legend_position="bottom",
        plot_margin=[30, 20, 10, 20],
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
