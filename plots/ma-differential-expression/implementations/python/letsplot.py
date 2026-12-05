""" anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-05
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic: green = gain/up-regulated, red = loss/down-regulated
UP_COLOR = "#009E73"  # Imprint position 1: brand green (growth/gain)
DOWN_COLOR = "#AE3030"  # Imprint position 5: matte red (loss/error)
ANYPLOT_AMBER = "#DDCC77"  # caution anchor — LOESS bias indicator

# Constants
ALPHA_CUT = 0.05  # adjusted p-value below this counts as significant
FC_THRESHOLD = 1.0  # log2 fold change of a 2-fold change
N_LABELED = 4  # strongest genes named per direction

# Columns: set these to your table's column names
MEAN_EXPR = "Mean expression (A)"  # role: mean_expression
LOG_FC = "Log₂ fold change (M)"  # role: log_fold_change
PADJ = "Adjusted p-value"  # role: significant
GENE = "Gene"  # role: gene_name

# Data: replace this block with your own table, for example df = pd.read_csv("deseq2_results.csv")
np.random.seed(42)
n_genes = 15000

mean_expression = np.random.uniform(0.5, 15, n_genes)

# Expression-dependent variance creates funnel shape (wider spread at low expression)
log_fold_change = np.random.normal(0, 0.3, n_genes)
low_expr_bias = 0.4 * np.exp(-0.3 * mean_expression)
log_fold_change += np.random.normal(0, low_expr_bias)

# Differentially expressed genes — only among moderately expressed genes, effect sizes thin out with |M|
n_up, n_down = 420, 380
eligible = np.where(mean_expression > 2)[0]
up_idx = np.random.choice(eligible, n_up, replace=False)
down_idx = np.random.choice(np.setdiff1d(eligible, up_idx), n_down, replace=False)
log_fold_change[up_idx] = 1.2 + np.random.exponential(0.8, n_up)
log_fold_change[down_idx] = -(1.2 + np.random.exponential(0.8, n_down))

padj = np.ones(n_genes)
padj[up_idx] = np.random.uniform(1e-20, 0.01, n_up)
padj[down_idx] = np.random.uniform(1e-20, 0.01, n_down)

# Gene symbols: real cancer-biology names on the strongest genes, placeholders elsewhere
gene_names = np.array([f"GENE{i:05d}" for i in range(n_genes)])
gene_names[up_idx[np.argsort(log_fold_change[up_idx])[::-1][:N_LABELED]]] = ["FOXM1", "CDK1", "MYC", "EGFR"]
gene_names[down_idx[np.argsort(log_fold_change[down_idx])[:N_LABELED]]] = ["CDKN1A", "RB1", "BRCA2", "TP53"]

df = pd.DataFrame({GENE: gene_names, MEAN_EXPR: mean_expression, LOG_FC: log_fold_change, PADJ: padj})

# Plot: reads only df and the constants above
REGULATION = "Regulation"
UP, DOWN, NS = "Up-regulated", "Down-regulated", "Not significant"
direction = np.where(df[LOG_FC] > 0, UP, DOWN)
df[REGULATION] = pd.Categorical(np.where(df[PADJ] < ALPHA_CUT, direction, NS), categories=[UP, DOWN, NS])
df_nonsig = df[df[REGULATION] == NS]
df_sig = df[df[REGULATION] != NS]

# Label the strongest genes per direction; each label sits straight above (up) or below (down)
# its point, all above (below) the strongest gene of the group, with neighbours in A on different tiers
top = pd.concat(
    [
        df_sig[df_sig[REGULATION] == UP].nlargest(N_LABELED, LOG_FC),
        df_sig[df_sig[REGULATION] == DOWN].nsmallest(N_LABELED, LOG_FC),
    ]
)
y_span = df[LOG_FC].max() - df[LOG_FC].min()
labels = []
for r, sign in [(UP, 1), (DOWN, -1)]:
    group = top[top[REGULATION] == r].sort_values(MEAN_EXPR)
    group = group.assign(rank=np.arange(len(group)) % 2)
    group["label_y"] = sign * (group[LOG_FC].abs().max() + y_span * (0.05 + 0.07 * group["rank"]))
    labels.append(group)
df_labels = pd.concat(labels)

x_max = df[MEAN_EXPR].max()
x_text = x_max + 0.15
df_notes = pd.DataFrame(
    {
        MEAN_EXPR: [x_text] * 4,
        LOG_FC: [FC_THRESHOLD + 0.3, 0.3, -0.35, -FC_THRESHOLD - 0.3],
        "note": [f"M = +{FC_THRESHOLD:g}", "M = 0", "LOESS fit", f"M = −{FC_THRESHOLD:g}"],
    }
)

plot = (
    ggplot(df, aes(x=MEAN_EXPR, y=LOG_FC))
    + geom_hline(yintercept=0, color=INK, size=0.8)
    + geom_hline(yintercept=FC_THRESHOLD, color=INK_SOFT, size=0.5, linetype="dashed")
    + geom_hline(yintercept=-FC_THRESHOLD, color=INK_SOFT, size=0.5, linetype="dashed")
    + geom_point(aes(color=REGULATION), data=df_nonsig, size=1.0, alpha=0.20)
    + geom_point(
        aes(color=REGULATION),
        data=df_sig,
        size=2.5,
        alpha=0.70,
        tooltips=layer_tooltips()
        .line(f"@{GENE}")
        .line(f"@{REGULATION}")
        .line(f"Mean expr: @{{{MEAN_EXPR}}}")
        .line(f"Log₂FC: @{{{LOG_FC}}}"),
    )
    + geom_smooth(color=ANYPLOT_AMBER, size=1.5, se=False, method="loess", span=0.3)
    + geom_segment(
        aes(x=MEAN_EXPR, y=LOG_FC, xend=MEAN_EXPR, yend="label_y"),
        data=df_labels,
        color=INK_SOFT,
        size=0.4,
        linetype="dotted",
    )
    + geom_label(
        aes(x=MEAN_EXPR, y="label_y", label=GENE),
        data=df_labels,
        color=INK,
        size=4,
        fill=ELEVATED_BG,
        alpha=0.90,
        label_padding=0.3,
        label_r=0.2,
        label_size=0.5,
    )
    + geom_text(aes(x=MEAN_EXPR, y=LOG_FC, label="note"), data=df_notes, color=INK_SOFT, size=3.5, hjust=0)
    + scale_color_manual(values={UP: UP_COLOR, DOWN: DOWN_COLOR, NS: INK_MUTED}, name=REGULATION)
    + labs(x=MEAN_EXPR, y=LOG_FC, title="ma-differential-expression · python · letsplot · anyplot.ai")
    + coord_cartesian(xlim=[0, x_max + 2.2])
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=INK_SOFT, size=0.2),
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
