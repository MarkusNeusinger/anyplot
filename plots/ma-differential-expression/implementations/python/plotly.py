"""anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from statsmodels.nonparametric.smoothers_lowess import lowess


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (full list); position 1 is the significant genes, position 3 the trend
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_SIG = IMPRINT_PALETTE[0]
COLOR_LOESS = IMPRINT_PALETTE[2]
COLOR_THRESHOLD = "#DDCC77"  # Imprint amber anchor — fold-change thresholds

# Constants
FOLD_CHANGE_THRESHOLD = 1.0  # |M| = 1 is a 2-fold change
LOESS_FRAC = 0.2  # share of genes in each local fit
N_LABELS = 10  # top differentially expressed genes that carry a name

# Columns: set these to your table's column names
MEAN_EXPR = "Mean Expression (A)"  # role: mean_expression
LFC = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant"  # role: significant
GENE = "Gene name"  # role: gene_name

# Data: replace this block with your own table, for example df = pd.read_csv("deseq2_results.csv")
np.random.seed(42)
n_genes = 15000

mean_expression = np.concatenate([np.random.normal(4, 1.5, 5000), np.random.normal(9, 2.5, 10000)])
mean_expression = np.abs(mean_expression)  # reflect the few negative draws instead of clipping

log_fold_change = np.random.normal(0, 0.3, n_genes)

n_de = 1200
de_indices = np.random.choice(n_genes, n_de, replace=False)
log_fold_change[de_indices] = np.random.choice([-1, 1], n_de) * (np.random.exponential(0.8, n_de) + 1.0)

noise_scale = 0.5 / (1 + mean_expression * 0.3)
log_fold_change += np.random.normal(0, noise_scale)

significant = (np.abs(log_fold_change) > 1.0) & (mean_expression > 2.0)
significant[de_indices] = np.abs(log_fold_change[de_indices]) > 0.8

gene_names = np.full(n_genes, None, dtype=object)
top_gene_names = ["BRCA1", "TP53", "MYC", "EGFR", "VEGFA", "IL6", "TNF", "STAT3", "KRAS", "CDK2"]
sig_indices = np.where(significant)[0]
top_de = np.argsort(np.abs(log_fold_change[sig_indices]))[-len(top_gene_names) :]
gene_names[sig_indices[top_de]] = top_gene_names

df = pd.DataFrame({MEAN_EXPR: mean_expression, LFC: log_fold_change, SIGNIFICANT: significant, GENE: gene_names})

# Plot: reads only df and the constants above
sig = df[df[SIGNIFICANT]]
non_sig = df[~df[SIGNIFICANT]]

# LOESS trend through the whole cloud
trend = lowess(df[LFC], df[MEAN_EXPR], frac=LOESS_FRAC, delta=0.005 * np.ptp(df[MEAN_EXPR]))

fig = go.Figure()

# Non-significant genes — muted, small and translucent so the band reads as density
fig.add_trace(
    go.Scatter(
        x=non_sig[MEAN_EXPR],
        y=non_sig[LFC],
        mode="markers",
        marker={"size": 3, "color": INK_MUTED, "opacity": 0.15, "line": {"width": 0}},
        name="Not significant",
        hovertemplate="A: %{x:.1f}<br>M: %{y:.2f}<extra>Not significant</extra>",
    )
)

# Significant genes — Imprint brand green (first series)
fig.add_trace(
    go.Scatter(
        x=sig[MEAN_EXPR],
        y=sig[LFC],
        mode="markers",
        marker={"size": 8, "color": COLOR_SIG, "opacity": 0.65, "line": {"width": 0.5, "color": PAGE_BG}},
        name="Significant (padj < 0.05)",
        hovertemplate="A: %{x:.1f}<br>M: %{y:.2f}<extra>Significant</extra>",
    )
)

# LOESS smoothing curve — Imprint blue
fig.add_trace(
    go.Scatter(
        x=trend[:, 0],
        y=trend[:, 1],
        mode="lines",
        line={"color": COLOR_LOESS, "width": 3},
        name="LOESS trend",
        hoverinfo="skip",
    )
)

# Reference line at M = 0 (no change) and the fold-change thresholds
fig.add_hline(y=0, line={"color": INK_SOFT, "width": 1.5, "dash": "dot"})
for sign in (1, -1):
    fig.add_hline(y=sign * FOLD_CHANGE_THRESHOLD, line={"color": COLOR_THRESHOLD, "width": 1.5, "dash": "dash"})

# Threshold labels at the right end of the threshold lines
for sign, text in ((1, "2-fold up"), (-1, "2-fold down")):
    fig.add_annotation(
        xref="paper",
        x=1,
        y=sign * FOLD_CHANGE_THRESHOLD,
        text=text,
        showarrow=False,
        font={"size": 12, "color": INK_SOFT},
        xanchor="left",
        yanchor="middle",
        xshift=6,
    )

# Name the top genes; labels fan out in tiers, sorted by A within each direction, so boxes stay apart
labelled = df[df[GENE].notna()]
for sign in (1, -1):
    group = labelled[np.sign(labelled[LFC]) == sign].sort_values(MEAN_EXPR)
    for rank, (_, gene) in enumerate(group.iterrows()):
        fig.add_annotation(
            x=gene[MEAN_EXPR],
            y=gene[LFC],
            text=gene[GENE],
            showarrow=True,
            arrowhead=2,
            arrowsize=0.8,
            arrowwidth=1.2,
            arrowcolor=INK_SOFT,
            ax=0,
            ay=-(24 + 22 * (rank % 3)) * sign,
            font={"size": 10, "color": INK},
            bgcolor=ELEVATED_BG,
            bordercolor=INK_SOFT,
            borderwidth=0.5,
            borderpad=3,
            opacity=0.95,
        )

title_text = "ma-differential-expression · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * min(1.0, 67 / len(title_text))))

fig.update_layout(
    autosize=False,
    title={
        "text": title_text,
        "font": {"size": title_fontsize, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
        "yanchor": "top",
    },
    xaxis={
        "title": {"text": MEAN_EXPR, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "showline": False,
    },
    yaxis={
        "title": {"text": LFC, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "showgrid": True,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "range": [df[LFC].min() - 2.0, df[LFC].max() + 3.0],
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "orientation": "h",
        "x": 1,
        "y": 1.1,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
    margin={"l": 80, "r": 100, "t": 125, "b": 60},
)

# Save — canonical 3200×1800 landscape (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
