"""anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.signal import savgol_filter


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette assignments
COLOR_SIG = "#009E73"  # Imprint position 1 — significant genes (first series)
COLOR_LOESS = "#4467A3"  # Imprint position 3 — LOESS trend line
COLOR_THRESHOLD = "#DDCC77"  # Imprint amber — fold-change threshold markers

# Constants
FOLD_CHANGE_THRESHOLD = 1  # log2 fold change of 2-fold, the conventional cut-off
N_LABELLED = 10  # genes with the largest |fold change| that get a name

# Columns: set these to your table's column names
MEAN_EXPRESSION = "Mean Expression (A)"  # role: mean_expression
LOG_FOLD_CHANGE = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant (padj < 0.05)"  # role: significant
GENE = "Gene"  # role: gene_name

# Data: replace this block with your own table, for example df = pd.read_csv("deseq2_results.csv")
np.random.seed(42)
n_genes = 15000

mean_expression = np.concatenate([np.random.normal(4, 1.5, 5000), np.random.normal(9, 2.5, 10000)])
mean_expression = np.clip(mean_expression, 0.5, 16)

log_fold_change = np.random.normal(0, 0.3, n_genes)

n_de = 1200
de_indices = np.random.choice(n_genes, n_de, replace=False)
log_fold_change[de_indices] = np.random.choice([-1, 1], n_de) * (np.random.exponential(0.8, n_de) + 1.0)

noise_scale = 0.5 / (1 + mean_expression * 0.3)
log_fold_change += np.random.normal(0, noise_scale)

significant = np.abs(log_fold_change) > 1.0
significant &= mean_expression > 2.0
significant[de_indices] = np.abs(log_fold_change[de_indices]) > 0.8

gene_names = np.array([f"Gene{i}" for i in range(n_genes)], dtype=object)
top_gene_names = ["BRCA1", "TP53", "MYC", "EGFR", "VEGFA", "IL6", "TNF", "STAT3", "KRAS", "CDK2"]
sig_indices = np.where(significant)[0]
top_de = np.argsort(np.abs(log_fold_change[sig_indices]))[-len(top_gene_names) :]
gene_names[sig_indices[top_de]] = top_gene_names

df = pd.DataFrame(
    {MEAN_EXPRESSION: mean_expression, LOG_FOLD_CHANGE: log_fold_change, SIGNIFICANT: significant, GENE: gene_names}
)

# Plot
is_sig = df[SIGNIFICANT].eq(True)
non_sig, sig = df[~is_sig], df[is_sig]
x_max = df[MEAN_EXPRESSION].max()

# LOESS-like smoothing curve via Savitzky-Golay filter
curve = df.dropna(subset=[MEAN_EXPRESSION, LOG_FOLD_CHANGE]).sort_values(MEAN_EXPRESSION)
window = min(501, len(curve) // 4 * 2 + 1)
smoothed = savgol_filter(curve[LOG_FOLD_CHANGE], window, min(3, window - 1))

fig = go.Figure()

# Non-significant genes — muted, recede into background
fig.add_trace(
    go.Scatter(
        x=non_sig[MEAN_EXPRESSION],
        y=non_sig[LOG_FOLD_CHANGE],
        mode="markers",
        marker={"size": 5, "color": INK_MUTED, "opacity": 0.3, "line": {"width": 0}},
        name="Not significant",
        hovertemplate="A: %{x:.1f}<br>M: %{y:.2f}<extra>Not significant</extra>",
    )
)

# Significant genes — Imprint brand green (first series)
fig.add_trace(
    go.Scatter(
        x=sig[MEAN_EXPRESSION],
        y=sig[LOG_FOLD_CHANGE],
        mode="markers",
        marker={"size": 8, "color": COLOR_SIG, "opacity": 0.65, "line": {"width": 0.5, "color": PAGE_BG}},
        name=SIGNIFICANT,
        hovertemplate="A: %{x:.1f}<br>M: %{y:.2f}<extra>Significant</extra>",
    )
)

# LOESS smoothing curve — Imprint blue
fig.add_trace(
    go.Scatter(
        x=curve[MEAN_EXPRESSION],
        y=smoothed,
        mode="lines",
        line={"color": COLOR_LOESS, "width": 3},
        name="LOESS trend",
        hoverinfo="skip",
    )
)

# Reference line at M = 0 (no fold change)
fig.add_hline(y=0, line={"color": INK_SOFT, "width": 1.5, "dash": "dot"})

# Fold-change threshold lines (amber = caution/threshold role)
fig.add_hline(y=FOLD_CHANGE_THRESHOLD, line={"color": COLOR_THRESHOLD, "width": 1.5, "dash": "dash"})
fig.add_hline(y=-FOLD_CHANGE_THRESHOLD, line={"color": COLOR_THRESHOLD, "width": 1.5, "dash": "dash"})

# Threshold labels — right-justified on the threshold lines, inside plot
fig.add_annotation(
    x=x_max,
    y=FOLD_CHANGE_THRESHOLD,
    text="2-fold up",
    showarrow=False,
    font={"size": 12, "color": COLOR_THRESHOLD},
    xanchor="right",
    yanchor="bottom",
    yshift=4,
    bgcolor=ELEVATED_BG,
    borderpad=2,
)
fig.add_annotation(
    x=x_max,
    y=-FOLD_CHANGE_THRESHOLD,
    text="2-fold down",
    showarrow=False,
    font={"size": 12, "color": COLOR_THRESHOLD},
    xanchor="right",
    yanchor="top",
    yshift=-4,
    bgcolor=ELEVATED_BG,
    borderpad=2,
)

# Name the genes with the largest |fold change|; offsets are staggered by expression rank
# so neighbouring labels sit at different heights and sides (the marks stay at their values)
top_rows = sig.loc[sig[LOG_FOLD_CHANGE].abs().nlargest(N_LABELLED).index].sort_values(MEAN_EXPRESSION)
for rank, (_, gene) in enumerate(top_rows.iterrows()):
    lfc = gene[LOG_FOLD_CHANGE]
    side = -1 if rank % 2 == 0 else 1
    reach = 24 + 10 * (rank * 2 % 5)
    fig.add_annotation(
        x=gene[MEAN_EXPRESSION],
        y=lfc,
        text=gene[GENE],
        showarrow=True,
        arrowhead=2,
        arrowsize=0.8,
        arrowwidth=1.2,
        arrowcolor=INK_SOFT,
        ax=side * 45,
        ay=-reach if lfc > 0 else reach,
        font={"size": 10, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=0.5,
        borderpad=3,
        opacity=0.9,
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
    },
    xaxis={
        "title": {"text": MEAN_EXPRESSION, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "mirror": False,
    },
    yaxis={
        "title": {"text": LOG_FOLD_CHANGE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "showgrid": True,
        "range": [df[LOG_FOLD_CHANGE].min() - 4, df[LOG_FOLD_CHANGE].max() + 5],
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "mirror": False,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "orientation": "h",
        "x": 0,
        "y": 1.02,
        "xanchor": "left",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 80, "r": 40, "t": 100, "b": 60},
)

# Save — canonical 3200×1800 landscape (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
