"""anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os
import sys


# Script filename shadows the installed pygal package when run as `python pygal.py`;
# dropping the script directory from sys.path lets the real package resolve.
sys.path.pop(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme-adaptive chrome tokens (Imprint style guide)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: full list in canonical order (series below use semantic positions)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FC_THRESHOLD = 1  # log2 fold change of a 2-fold change
ALPHA_CUTOFF = 0.05  # significance threshold on the adjusted p-value
N_TOP = 10  # genes labeled as top hits
MAX_NONSIG = 1800  # non-significant points drawn (SVG size limit of pygal)

# Columns: set these to your table's column names
MEAN_EXPRESSION = "Mean Expression (A)"  # role: mean_expression
LOG_FOLD_CHANGE = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant (p<0.05)"  # role: significant
GENE_NAME = "Gene"  # role: gene_name
P_VALUE = "Adjusted p-value"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("deseq2_results.csv")
# Simulated RNA-seq differential expression results
np.random.seed(42)
n_genes = 15000
mean_expression = np.random.exponential(scale=3, size=n_genes) + 1
log_fold_change = np.random.normal(0, 0.3, n_genes)

# Truly differentially expressed genes (~8% up, ~7% down)
n_up = 1200
n_down = 1050
up_idx = np.random.choice(n_genes, n_up, replace=False)
remaining = np.setdiff1d(np.arange(n_genes), up_idx)
down_idx = np.random.choice(remaining, n_down, replace=False)
log_fold_change[up_idx] = np.random.normal(2.5, 0.8, n_up)
log_fold_change[down_idx] = np.random.normal(-2.2, 0.7, n_down)

# p-values: small for DE genes, uniform noise otherwise
p_values = np.ones(n_genes)
p_values[up_idx] = 10 ** (-np.random.uniform(2, 10, n_up))
p_values[down_idx] = 10 ** (-np.random.uniform(2, 10, n_down))
noise_idx = np.setdiff1d(np.arange(n_genes), np.concatenate([up_idx, down_idx]))
p_values[noise_idx] = np.random.uniform(0.01, 1.0, len(noise_idx))

gene_names = [f"Gene{i}" for i in range(n_genes)]
top_names = ["BRCA1", "TP53", "MYC", "EGFR", "KRAS", "PTEN", "CDK2", "RB1", "AKT1", "VEGFA"]
for i, name in zip(np.argsort(p_values)[: len(top_names)], top_names, strict=False):
    gene_names[i] = name

df = pd.DataFrame(
    {
        GENE_NAME: gene_names,
        MEAN_EXPRESSION: mean_expression,
        LOG_FOLD_CHANGE: log_fold_change,
        P_VALUE: p_values,
        SIGNIFICANT: p_values < ALPHA_CUTOFF,
    }
)

# Plot
a_all = df[MEAN_EXPRESSION].to_numpy()
m_all = df[LOG_FOLD_CHANGE].to_numpy()

# LOESS-like smoothing curve (binned means, then a moving average)
sort_order = np.argsort(a_all)
sorted_a = a_all[sort_order]
sorted_m = m_all[sort_order]
n_bins = 30
bin_edges = np.percentile(sorted_a, np.linspace(0, 100, n_bins + 1))
smooth_x: list[float] = []
raw_y: list[float] = []
for b in range(n_bins):
    mask = (sorted_a >= bin_edges[b]) & (sorted_a < bin_edges[b + 1])
    if mask.sum() > 20:
        smooth_x.append(float(np.median(sorted_a[mask])))
        raw_y.append(float(np.mean(sorted_m[mask])))
smooth_y = np.array(raw_y)
for _ in range(4):
    smoothed = np.copy(smooth_y)
    for j in range(1, len(smoothed) - 1):
        smoothed[j] = (smooth_y[j - 1] + smooth_y[j] + smooth_y[j + 1]) / 3
    smooth_y = smoothed

top_idx = df[P_VALUE].nsmallest(N_TOP).index
top_set = set(top_idx.tolist())

# Large non-significant cloud is subsampled for pygal's SVG size
np.random.seed(42)
nonsig_indices = np.where(~df[SIGNIFICANT].to_numpy())[0]
nonsig_sample = np.random.choice(nonsig_indices, min(MAX_NONSIG, len(nonsig_indices)), replace=False)


def to_point(i, star=""):
    a, m, p = a_all[i], m_all[i], df[P_VALUE].iat[i]
    return {
        "value": (round(float(a), 2), round(float(m), 2)),
        "label": f"{star}{df[GENE_NAME].iat[i]} | A={a:.1f}, M={m:.2f}, p={p:.2e}",
    }


nonsig_points = [to_point(i) for i in nonsig_sample]
sig_rows = [i for i in np.where(df[SIGNIFICANT].to_numpy())[0] if i not in top_set]
sig_up_points = [to_point(i) for i in sig_rows if m_all[i] > 0]
sig_down_points = [to_point(i) for i in sig_rows if m_all[i] <= 0]
labeled_points = [to_point(i, "★ ") for i in top_idx]

x_min = 0.0
x_max = float(a_all.max())

# Semantic exception: upregulated → Imprint green (up/gain), downregulated → Imprint matte red.
# Non-significant uses INK_MUTED (theme-adaptive muted anchor).
SERIES_COLORS = (
    INK_MUTED,  # non-significant
    IMPRINT_PALETTE[0],  # upregulated
    IMPRINT_PALETTE[4],  # downregulated
    INK,  # M=0 reference line
    INK_SOFT,  # +threshold
    INK_SOFT,  # -threshold
    IMPRINT_PALETTE[1],  # LOESS trend
    IMPRINT_PALETTE[2],  # top DE genes
)

# Style: Imprint palette + theme-adaptive chrome ---
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=SERIES_COLORS,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity=0.4,
    opacity_hover=0.95,
)

# Chart (landscape 3200×1800 — canonical size) ---
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="ma-differential-expression · python · pygal · anyplot.ai",
    x_title=MEAN_EXPRESSION,
    y_title=LOG_FOLD_CHANGE,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=24,
    dots_size=5,
    stroke=False,
    show_x_guides=True,
    show_y_guides=True,
    truncate_legend=-1,
    print_values=False,
    dynamic_print_values=True,
    js=[],
    x_label_rotation=0,
    margin_bottom=110,
)

# Non-significant genes — muted background cloud
chart.add("Not Significant", nonsig_points, dots_size=3)

# Upregulated significant — Imprint green; larger dots than downregulated for CVD redundancy
chart.add(f"Upregulated (p<{ALPHA_CUTOFF})", sig_up_points, dots_size=10)

# Downregulated significant — Imprint matte red; smaller to distinguish from upregulated
chart.add(f"Downregulated (p<{ALPHA_CUTOFF})", sig_down_points, dots_size=5)

# M = 0 reference line (no change)
chart.add("M = 0", [(x_min, 0), (x_max, 0)], stroke=True, show_dots=False, stroke_style={"width": 5})

# M = +1 threshold (2-fold up)
chart.add(
    f"+{2**FC_THRESHOLD}-fold",
    [(x_min, FC_THRESHOLD), (x_max, FC_THRESHOLD)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 4, "dasharray": "14, 8"},
)

# M = -1 threshold (2-fold down)
chart.add(
    f"−{2**FC_THRESHOLD}-fold",
    [(x_min, -FC_THRESHOLD), (x_max, -FC_THRESHOLD)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 4, "dasharray": "14, 8"},
)

# LOESS smoothing curve — Imprint lavender; no dots so the curve stands out from scatter
chart.add(
    "LOESS trend",
    [(round(x, 2), round(y, 3)) for x, y in zip(smooth_x, smooth_y, strict=False)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 11},
)

# Top DE genes — Imprint blue, large prominent dots
chart.add("Top DE genes", labeled_points, dots_size=16, stroke=False)

# Save ---
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
chart.render_to_png(f"plot-{THEME}.png")
