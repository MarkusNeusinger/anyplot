""" anyplot.ai
volcano-basic: Volcano Plot for Statistical Significance
Library: plotly 7.1.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_UP = IMPRINT_PALETTE[4]  # semantic: red for up-regulated
COLOR_DOWN = IMPRINT_PALETTE[2]  # semantic: blue for down-regulated
COLOR_NEUTRAL = "#6B6A63" if THEME == "light" else "#A8A79F"  # muted anchor for the unchanged mass

# Constants
FC_THRESHOLD = 1.0  # |log2 fold change| cutoff (2-fold change)
P_THRESHOLD = 0.05  # significance cutoff on the p-value
N_LABELED = 3  # how many top significant features per arm get a name

# Columns: set these to your table's column names
FOLD_CHANGE = "log₂ fold change in blood (after vs. before the marathon)"  # role: log2_fold_change
SIGNIFICANCE = "-log₁₀(p-value)"  # role: neg_log10_pvalue
RNA = "Small RNA"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("results.csv")
rng = np.random.default_rng(42)
n_up, n_down, n_flat = 35, 22, 743
n_rna = n_up + n_down + n_flat
# Unchanged small RNAs: fold changes near zero, p-values spread evenly from 0 to 1
fc_flat = rng.normal(0, 0.5, n_flat)
p_flat = rng.uniform(1e-4, 1, n_flat)
# Larger changes are somewhat more significant even among the unchanged mass
y_flat = -np.log10(p_flat) + 1.0 * np.abs(fc_flat) * rng.uniform(0, 1.2, n_flat)
# Changed small RNAs: significance grows with the size of the change
fc_up = rng.uniform(1.1, 3.6, n_up)
fc_down = -rng.uniform(1.1, 3.3, n_down)
fc_changed = np.concatenate([fc_up, fc_down])
y_changed = np.clip(0.4 + 2.6 * np.abs(fc_changed) + rng.normal(0, 1.5, n_up + n_down), 0.3, 12.3)
fold_change = np.concatenate([fc_flat, fc_changed])
neg_log_p = np.concatenate([y_flat, y_changed])
codes = rng.choice(np.arange(1, 1000), size=n_rna, replace=False)
df = pd.DataFrame({FOLD_CHANGE: fold_change, SIGNIFICANCE: neg_log_p, RNA: [f"sR-{c:04d}" for c in codes]})

# Plot: reads only df and the constants above
y_cut = -np.log10(P_THRESHOLD)
is_sig = df[SIGNIFICANCE] > y_cut
groups = [
    ("Not significant", ~(is_sig & (df[FOLD_CHANGE].abs() > FC_THRESHOLD)), COLOR_NEUTRAL, 5, 0.4),
    ("Down-regulated", is_sig & (df[FOLD_CHANGE] < -FC_THRESHOLD), COLOR_DOWN, 7, 0.8),
    ("Up-regulated", is_sig & (df[FOLD_CHANGE] > FC_THRESHOLD), COLOR_UP, 7, 0.8),
]

fig = go.Figure()
for name, mask, color, size, opacity in groups:
    rows = df[mask]
    fig.add_trace(
        go.Scatter(
            x=rows[FOLD_CHANGE],
            y=rows[SIGNIFICANCE],
            mode="markers",
            marker=dict(size=size, color=color, opacity=opacity),
            name=name,
            text=rows[RNA],
            hovertemplate="%{text}<br>log₂FC: %{x:.2f}<br>-log₁₀(p): %{y:.2f}<extra></extra>",
        )
    )

# Threshold lines
line_style = dict(color=INK_SOFT, width=1.5, dash="dash")
fig.add_hline(y=y_cut, line=line_style)
fig.add_vline(x=-FC_THRESHOLD, line=line_style)
fig.add_vline(x=FC_THRESHOLD, line=line_style)

# Name the most significant features of each arm, each code right beside its own point.
# Offsets per rank within an arm: (xanchor, xshift, yanchor, yshift); the two top points
# of the up arm sit close together, so their codes go above and to the left.
LABEL_SIDES = {
    "Up-regulated": [("center", 0, "bottom", 8), ("right", -8, "middle", 0), ("left", 8, "middle", 0)],
    "Down-regulated": [("left", 8, "middle", 0), ("right", -8, "middle", 0), ("left", 8, "middle", 0)],
}
annotations = []
for name, mask, _, _, _ in groups[1:]:
    for rank, (_, row) in enumerate(df[mask].nlargest(N_LABELED, SIGNIFICANCE).iterrows()):
        xanchor, xshift, yanchor, yshift = LABEL_SIDES[name][rank]
        annotations.append(
            dict(
                x=row[FOLD_CHANGE],
                y=row[SIGNIFICANCE],
                text=row[RNA],
                showarrow=False,
                xanchor=xanchor,
                xshift=xshift,
                yanchor=yanchor,
                yshift=yshift,
                font=dict(size=10, color=INK),
            )
        )

# Style
title = "Small RNAs After a Marathon · volcano-basic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=70, r=110, t=60, b=60),
    title=dict(text=title, font=dict(size=16, color=INK), x=0.5, xanchor="center"),
    xaxis=dict(
        range=[df[FOLD_CHANGE].min() - 0.8, df[FOLD_CHANGE].max() + 0.8],
        title=dict(text=FOLD_CHANGE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        zeroline=False,
        gridcolor=GRID,
        linecolor=INK_SOFT,
    ),
    yaxis=dict(
        title=dict(text=SIGNIFICANCE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        zeroline=False,
        gridcolor=GRID,
        linecolor=INK_SOFT,
        range=[0, df[SIGNIFICANCE].max() * 1.12],
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    legend=dict(
        font=dict(size=10, color=INK_SOFT),
        x=1.02,
        xanchor="left",
        y=1,
        yanchor="top",
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        itemsizing="constant",
    ),
    annotations=annotations,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
