""" anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_point,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_manual,
    scale_color_manual,
    scale_shape_manual,
    scale_size_manual,
    scale_x_continuous,
    stat_smooth,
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

# Semantic Imprint palette: green=gain, matte-red=loss, muted=background noise
COLOR_UP = "#009E73"  # Imprint position 1 — upregulation (positive/gain)
COLOR_DOWN = "#AE3030"  # Imprint position 5 — downregulation (loss/error)
COLOR_LOESS = "#4467A3"  # Imprint position 3 — smoothing curve
COLOR_NS = INK_MUTED  # theme-adaptive muted — non-significant genes
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FOLD_THRESHOLD = 1.0  # 2-fold change on the log2 scale
N_LABELS = 8  # genes named on the plot

# Columns
MEAN_EXPR = "mean_expression"  # role: mean_expression
LOG_FC = "log_fold_change"  # role: log_fold_change
SIGNIFICANT = "significant"  # role: significant
GENE = "gene_name"  # role: gene_name
CATEGORY = "category"  # role: extra

# Data: T-cell activation study (activated vs resting); replace this block with your own table,
# for example df = pd.read_csv("deseq2_results.csv")
np.random.seed(42)
n_genes = 15000

mean_expression = np.random.uniform(0, 15, n_genes)
log_fold_change = np.random.normal(0, 0.5, n_genes)
log_fold_change += 0.12 * np.sin(mean_expression * 0.25)

n_sig = int(n_genes * 0.08)
sig_indices = np.random.choice(n_genes, n_sig, replace=False)
log_fold_change[sig_indices] *= np.random.uniform(2.5, 5.0, n_sig)

significant = np.abs(log_fold_change) > 1.0
significant[sig_indices[: n_sig // 2]] = True

category = np.where(~significant, "Not significant", np.where(log_fold_change > 0, "Upregulated", "Downregulated"))

# T-cell activation markers go to the genes with the strongest |LFC| x sqrt(baseMean)
gene_names = [f"Gene{i}" for i in range(n_genes)]
pvalue_score = np.abs(log_fold_change) * np.sqrt(mean_expression + 1)
immune_genes = ["IL2", "IFNG", "IL4", "FOXP3", "CD69", "TNF", "GATA3", "TBX21"]
top_idx = np.argsort(pvalue_score)[-len(immune_genes) :]
for i, idx in enumerate(top_idx):
    gene_names[idx] = immune_genes[i]

df = pd.DataFrame(
    {
        MEAN_EXPR: mean_expression,
        LOG_FC: log_fold_change,
        SIGNIFICANT: significant,
        GENE: gene_names,
        CATEGORY: pd.Categorical(
            category, categories=["Downregulated", "Not significant", "Upregulated"], ordered=True
        ),
    }
)

# Plot
# Per-level styling by position: down, not significant, up; further levels fall back to the palette
levels = sorted(df[CATEGORY].dropna().unique())
base_styles = [(COLOR_DOWN, 0.8, "v", 2.0), (COLOR_NS, 0.15, "o", 1.0), (COLOR_UP, 0.8, "^", 2.0)]
fallback_styles = [(color, 0.8, "s", 2.0) for color in IMPRINT_PALETTE[1:]]
level_style = dict(zip(levels, base_styles + fallback_styles, strict=False))
level_colors = {k: v[0] for k, v in level_style.items()}
level_alpha = {k: v[1] for k, v in level_style.items()}
level_shape = {k: v[2] for k, v in level_style.items()}
level_size = {k: v[3] for k, v in level_style.items()}

score = df[LOG_FC].abs() * np.sqrt(df[MEAN_EXPR] + 1)
df_labels = df.loc[score.nlargest(N_LABELS).index].copy()
df_labels["label_y"] = df_labels[LOG_FC] + np.where(df_labels[LOG_FC] > 0, 0.7, -0.7)

X_END = df[MEAN_EXPR].max()
loess_end = df.loc[df[MEAN_EXPR] > X_END - 0.5, LOG_FC].mean()  # local average at the right end, where the label sits

plot = (
    ggplot(df, aes(x=MEAN_EXPR, y=LOG_FC, color=CATEGORY, shape=CATEGORY))
    + geom_point(aes(alpha=CATEGORY, size=CATEGORY), stroke=0)
    + geom_hline(yintercept=0, color=INK, size=0.8, alpha=0.5)
    + geom_hline(yintercept=FOLD_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.5)
    + geom_hline(yintercept=-FOLD_THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.5)
    + annotate(
        "text",
        x=X_END + 0.25,
        y=FOLD_THRESHOLD,
        label="±2-fold\nthreshold",
        size=7,
        color=INK_SOFT,
        ha="left",
        va="bottom",
        lineheight=0.9,
    )
    + annotate("text", x=X_END + 0.25, y=loess_end, label="LOESS", size=7, color=COLOR_LOESS, ha="left", va="bottom")
    + stat_smooth(aes(group=1), method="lowess", color=COLOR_LOESS, size=1.8, se=False, span=0.3, linetype="solid")
    + geom_text(
        aes(x=MEAN_EXPR, y="label_y", label=GENE),
        data=df_labels,
        color=INK,
        size=5.5,
        fontstyle="italic",
        inherit_aes=False,
        show_legend=False,
    )
    + scale_x_continuous(breaks=np.arange(0, X_END + 1, 3), expand=(0.01, 0, 0.17, 0))
    + scale_color_manual(values=level_colors, limits=levels)
    + scale_alpha_manual(values=level_alpha, limits=levels)
    + scale_shape_manual(values=level_shape, limits=levels)
    + scale_size_manual(values=level_size, limits=levels)
    + labs(
        x="Mean Expression (A)",
        y="Log₂ Fold Change (M)",
        title="ma-differential-expression · python · plotnine · anyplot.ai",
        color="",
        shape="",
    )
    + guides(
        color=guide_legend(override_aes={"alpha": 1, "size": 3}),
        shape=guide_legend(override_aes={"alpha": 1, "size": 3}),
        alpha="none",
        size="none",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        axis_line=element_line(color=INK_SOFT),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_blank(),
        legend_position="top",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
