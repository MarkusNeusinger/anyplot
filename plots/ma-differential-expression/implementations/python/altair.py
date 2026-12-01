"""anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint palette)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — semantic assignment for DE context:
# upregulated (gain) → brand green pos 1; downregulated (loss) → matte red pos 5
COLOR_UP = "#009E73"  # Imprint pos 1: brand green
COLOR_DOWN = "#AE3030"  # Imprint pos 5: matte red (semantic anchor for loss/down)
COLOR_LOESS = "#BD8233"  # Imprint pos 4: ochre (diagnostic overlay)

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FC_THRESHOLD = 1.0  # |log2 fold change| of 2-fold change, drawn as dashed lines
N_LABELED = 3  # top genes labeled on each side

# Columns: set these to your table's column names
MEAN_EXPRESSION = "Mean Expression (A)"  # role: mean_expression
LOG_FOLD_CHANGE = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant"  # role: significant
GENE_NAME = "Gene"  # role: gene_name

# Data: replace this block with your own table, for example df = pd.read_csv("deseq2_results.csv")
np.random.seed(42)
n_genes = 15000

# Right-skewed expression levels on a bounded 0-16 range (beta draw, no clipping)
mean_expression = 16 * np.random.beta(1.6, 3.2, n_genes)

log_fold_change = np.random.normal(0, 0.4, n_genes)
n_up = 400
n_down = 350
up_idx = np.random.choice(n_genes, n_up, replace=False)
remaining = np.setdiff1d(np.arange(n_genes), up_idx)
down_idx = np.random.choice(remaining, n_down, replace=False)
log_fold_change[up_idx] = np.random.uniform(1.0, 4.5, n_up)
log_fold_change[down_idx] = np.random.uniform(-4.5, -1.0, n_down)

significant = np.zeros(n_genes, dtype=bool)
significant[up_idx] = True
significant[down_idx] = True

gene_names = [f"GENE{i:05d}" for i in range(n_genes)]

df = pd.DataFrame(
    {
        MEAN_EXPRESSION: mean_expression,
        LOG_FOLD_CHANGE: log_fold_change,
        SIGNIFICANT: significant,
        GENE_NAME: gene_names,
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_FIELD = MEAN_EXPRESSION.translate(ESCAPE)
Y_FIELD = LOG_FOLD_CHANGE.translate(ESCAPE)
GENE_FIELD = GENE_NAME.translate(ESCAPE)

df["status"] = np.where(
    ~df[SIGNIFICANT], "Not significant", np.where(df[LOG_FOLD_CHANGE] > 0, "Upregulated", "Downregulated")
)
df_nonsig = df[~df[SIGNIFICANT]]
df_sig = df[df[SIGNIFICANT]]

# Label the most extreme significant genes on each side (away from the x edges so the text fits), skipping candidates that sit
# within 1.5 expression units of an already chosen label on the same side (text only)
chosen = []
for ordered in (df_sig.sort_values(LOG_FOLD_CHANGE, ascending=False), df_sig.sort_values(LOG_FOLD_CHANGE)):
    side = []
    for _, row in ordered[ordered[MEAN_EXPRESSION].between(1.5, 14.5)].iterrows():
        if all(abs(row[MEAN_EXPRESSION] - other[MEAN_EXPRESSION]) > 1.5 for other in side):
            side.append(row)
        if len(side) == N_LABELED:
            break
    chosen += side
df_labels = pd.DataFrame(chosen, columns=df_sig.columns)

# Background shading between the fold-change thresholds
fc_band = (
    alt.Chart(pd.DataFrame({"lo": [-FC_THRESHOLD], "hi": [FC_THRESHOLD]}))
    .mark_rect(color=INK_SOFT, opacity=0.11)
    .encode(y="lo:Q", y2="hi:Q")
)

# Symmetric y range with room for the labels
y_limit = np.ceil(df[LOG_FOLD_CHANGE].abs().max()) + 1

# One status scale shared by every layer, so a single legend keys all four
STATUS_DOMAIN = ["Upregulated", "Downregulated", "Not significant", "LOESS trend"]
color_scale = alt.Scale(domain=STATUS_DOMAIN, range=[COLOR_UP, COLOR_DOWN, INK_MUTED, COLOR_LOESS])
shape_scale = alt.Scale(domain=STATUS_DOMAIN, range=["triangle-up", "triangle-down", "circle", "stroke"])
status_legend = alt.Legend(
    title=None,
    labelFontSize=10,
    symbolSize=80,
    orient="top",
    direction="horizontal",
    padding=6,
    symbolOpacity=1,
    symbolStrokeWidth=3,
)
# Non-significant points: small, faint, muted
points_nonsig = (
    alt.Chart(df_nonsig)
    .mark_point(filled=True, size=15, opacity=0.2, strokeWidth=0)
    .encode(
        color=alt.Color("status:N", scale=color_scale, legend=status_legend),
        shape=alt.Shape("status:N", scale=shape_scale, legend=status_legend),
        x=alt.X(X_FIELD, type="quantitative", title=MEAN_EXPRESSION),
        y=alt.Y(Y_FIELD, type="quantitative", title=LOG_FOLD_CHANGE, scale=alt.Scale(domain=[-y_limit, y_limit])),
        tooltip=[
            alt.Tooltip(GENE_FIELD, type="nominal", title=GENE_NAME),
            alt.Tooltip(X_FIELD, type="quantitative", title=MEAN_EXPRESSION, format=".2f"),
            alt.Tooltip(Y_FIELD, type="quantitative", title=LOG_FOLD_CHANGE, format=".2f"),
        ],
    )
)

# Hover highlight for significant genes
highlight = alt.selection_point(on="pointerover", fields=[GENE_NAME], empty=False)

# Significant points: color + shape redundant encoding for accessibility
points_sig = (
    alt.Chart(df_sig)
    .mark_point(filled=True, stroke=PAGE_BG, strokeWidth=0.5)
    .encode(
        x=alt.X(X_FIELD, type="quantitative"),
        y=alt.Y(Y_FIELD, type="quantitative"),
        color=alt.Color("status:N", scale=color_scale, legend=status_legend),
        shape=alt.Shape("status:N", scale=shape_scale, legend=status_legend),
        size=alt.condition(highlight, alt.value(100), alt.value(50)),
        tooltip=[
            alt.Tooltip(GENE_FIELD, type="nominal", title=GENE_NAME),
            alt.Tooltip(X_FIELD, type="quantitative", title=MEAN_EXPRESSION, format=".2f"),
            alt.Tooltip(Y_FIELD, type="quantitative", title=LOG_FOLD_CHANGE, format=".2f"),
            alt.Tooltip("status:N", title="Status"),
        ],
    )
    .add_params(highlight)
)

# Reference lines: no change and the fold-change thresholds
zero_line = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=INK, strokeWidth=1.5, opacity=0.7).encode(y="y:Q")
fc_thresholds = (
    alt.Chart(pd.DataFrame({"y": [-FC_THRESHOLD, FC_THRESHOLD]}))
    .mark_rule(color=INK_SOFT, strokeWidth=1.5, strokeDash=[6, 4], opacity=0.6)
    .encode(y="y:Q")
)

# LOESS trend to reveal expression-dependent bias
loess_line = (
    alt.Chart(df)
    .transform_loess(X_FIELD, Y_FIELD, bandwidth=0.3)
    .transform_calculate(status="'LOESS trend'")
    .mark_line(strokeWidth=2.5, opacity=0.75)
    .encode(
        x=alt.X(X_FIELD, type="quantitative"),
        y=alt.Y(Y_FIELD, type="quantitative"),
        color=alt.Color("status:N", scale=color_scale, legend=status_legend),
    )
)

# Gene labels for the top DE genes
label_text = alt.Text(GENE_FIELD, type="nominal")
labels = alt.layer(
    *[
        alt.Chart(df_labels[df_labels[LOG_FOLD_CHANGE] * sign > 0])
        .mark_text(fontSize=12, fontStyle="italic", fontWeight="bold", color=INK, dy=offset, align="center")
        .encode(x=alt.X(X_FIELD, type="quantitative"), y=alt.Y(Y_FIELD, type="quantitative"), text=label_text)
        for sign, offset in ((1, -12), (-1, 14))
    ]
)

# Style
chart = (
    (fc_band + zero_line + fc_thresholds + points_nonsig + points_sig + loess_line + labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "ma-differential-expression · python · altair · anyplot.ai",
            fontSize=16,
            color=INK,
            anchor="middle",
            offset=8,
            subtitle="RNA-seq differential expression: upregulated (green) and downregulated (red) genes",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=4,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke="transparent")
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titlePadding=10,
        titleColor=INK,
        labelColor=INK_SOFT,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        tickSize=4,
        grid=True,
        gridOpacity=0.15,
        gridColor=INK,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        symbolSize=80,
        padding=6,
    )
    .interactive()
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
