""" anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-05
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

# Imprint palette (all eight positions, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_SIG = IMPRINT_PALETTE[0]  # significant genes (first series)
COLOR_LOESS = IMPRINT_PALETTE[2]  # LOESS trend line
COLOR_THRESHOLD = "#DDCC77"  # Imprint amber — fold-change thresholds

# Constants
FC_THRESHOLD = 1.0  # log2 fold change of a 2-fold change
LOESS_FRAC = 0.2  # share of genes in each local fit
N_LABELS = 8  # number of top genes that get a name

# Columns: set these to your table's column names
MEAN_EXPR = "Mean Expression (A)"  # role: mean_expression
LOG_FC = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant (padj < 0.05)"  # role: significant
GENE = "Gene"  # role: gene_name

# Data: replace this block with your own table, for example df = pd.read_csv("deseq2_results.csv")
rng = np.random.default_rng(42)
n_genes = 15000
n_de = 1200

mean_expression = np.concatenate([rng.gamma(7.0, 0.6, 5000), rng.normal(9, 2.5, 10000)])
log_fold_change = rng.normal(0, 0.3, n_genes)

de_indices = rng.choice(n_genes, n_de, replace=False)
log_fold_change[de_indices] = rng.choice([-1, 1], n_de) * (rng.exponential(0.8, n_de) + 1.0)
log_fold_change += rng.normal(0, 0.5 / (1 + mean_expression * 0.3))

significant = (np.abs(log_fold_change) > 1.0) & (mean_expression > 2.0)
significant[de_indices] = np.abs(log_fold_change[de_indices]) > 0.8

gene_names = np.array([f"Gene{i}" for i in range(n_genes)], dtype=object)
top_gene_names = ["BRCA1", "TP53", "MYC", "EGFR", "VEGFA", "IL6", "TNF", "STAT3", "KRAS", "CDK2"]
sig_indices = np.where(significant)[0]
top_de = sig_indices[np.argsort(np.abs(log_fold_change[sig_indices]))[-N_LABELS:]]
gene_names[top_de] = top_gene_names[:N_LABELS]

df = pd.DataFrame({MEAN_EXPR: mean_expression, LOG_FC: log_fold_change, SIGNIFICANT: significant, GENE: gene_names})

# Plot
x_all = df[MEAN_EXPR].to_numpy()
y_all = df[LOG_FC].to_numpy()
is_sig = df[SIGNIFICANT].fillna(False).to_numpy(dtype=bool)

trend = lowess(y_all, x_all, frac=LOESS_FRAC, it=0, delta=0.01 * np.ptp(x_all))

fig = go.Figure()

# Non-significant genes — small, faint, recede into the background
fig.add_trace(
    go.Scatter(
        x=x_all[~is_sig],
        y=y_all[~is_sig],
        mode="markers",
        marker={"size": 3, "color": INK_MUTED, "opacity": 0.15, "line": {"width": 0}},
        name="Not significant",
        showlegend=False,
        hovertemplate="A: %{x:.1f}<br>M: %{y:.2f}<extra>Not significant</extra>",
    )
)
# Legend-only entry: the faint trace opacity would make its legend glyph vanish on the dark page
fig.add_trace(
    go.Scatter(
        x=[None],
        y=[None],
        mode="markers",
        marker={"size": 6, "color": INK_MUTED, "opacity": 0.7},
        name="Not significant",
    )
)

# Significant genes — Imprint brand green (first series)
fig.add_trace(
    go.Scatter(
        x=x_all[is_sig],
        y=y_all[is_sig],
        mode="markers",
        marker={"size": 6, "color": COLOR_SIG, "opacity": 0.65, "line": {"width": 0.5, "color": PAGE_BG}},
        name=SIGNIFICANT,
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

# Reference line at M = 0 and fold-change thresholds (amber)
fig.add_hline(y=0, line={"color": INK_SOFT, "width": 1.5, "dash": "dot"})
for sign, anchor, shift, label in [(1, "bottom", 4, "2-fold up"), (-1, "top", -4, "2-fold down")]:
    fig.add_hline(y=sign * FC_THRESHOLD, line={"color": COLOR_THRESHOLD, "width": 1.5, "dash": "dash"})
    fig.add_annotation(
        x=0.995,
        xref="x domain",
        y=sign * FC_THRESHOLD,
        text=label,
        showarrow=False,
        font={"size": 11, "color": INK_SOFT},
        xanchor="right",
        yanchor=anchor,
        yshift=shift,
    )

# Name the top genes; labels sit on the outer side of their point, spread left and right of it
sig_rows = df[is_sig]
labelled = sig_rows.loc[sig_rows[LOG_FC].abs().nlargest(N_LABELS).index].sort_values(MEAN_EXPR)
for rank, (_, gene) in enumerate(labelled.iterrows()):
    up = gene[LOG_FC] > 0
    fig.add_annotation(
        x=gene[MEAN_EXPR],
        y=gene[LOG_FC],
        text=gene[GENE],
        showarrow=True,
        arrowhead=2,
        arrowsize=0.8,
        arrowwidth=1,
        arrowcolor=INK_SOFT,
        ax=(-1 if rank % 2 else 1) * 22,
        ay=-22 - 10 * (rank % 3) if up else 22 + 10 * (rank % 3),
        font={"size": 10, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=0.5,
        borderpad=2,
        opacity=0.95,
    )

title_text = "ma-differential-expression · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * min(1.0, 67 / len(title_text))))

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": title_text,
        "font": {"size": title_fontsize, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": MEAN_EXPR, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "showline": False,
    },
    yaxis={
        "title": {"text": LOG_FC, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "showgrid": True,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "orientation": "h",
        "x": 0.0,
        "y": 1.0,
        "xanchor": "left",
        "yanchor": "bottom",
        "bgcolor": "rgba(0,0,0,0)",
        "itemsizing": "constant",
    },
    margin={"l": 80, "r": 40, "t": 70, "b": 60},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
