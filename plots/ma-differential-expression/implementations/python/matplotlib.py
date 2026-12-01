"""anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os
import sys


# Remove the script's own directory from sys.path so that this file (matplotlib.py)
# doesn't shadow the installed matplotlib package when run from its own directory.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not p or os.path.abspath(p) != _here]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.interpolate import UnivariateSpline


# Theme tokens — Imprint palette (see default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic assignment for directional expression
UP_COLOR = "#009E73"  # position 1, brand green — upregulated (gain)
DOWN_COLOR = "#AE3030"  # position 5, matte red — downregulated (loss, semantic exception)
TREND_COLOR = "#4467A3"  # position 3, blue — smoothed trend

# Constants
FC_THRESHOLD = 1.0  # log2 fold change of a 2-fold change

# Columns: set these to your table's column names
MEAN_EXPR = "Mean Expression (A)"  # role: mean_expression
LOG_FC = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant"  # role: significant
GENE = "Gene name"  # role: gene_name

# Data: replace this block with your own table, for example df = pd.read_csv("deseq2_results.csv")
np.random.seed(42)
n_genes = 15000

mean_expression = np.random.exponential(scale=3.0, size=n_genes) + 0.5
log_fold_change = np.random.normal(0, 0.4, size=n_genes)

up_idx = np.random.choice(n_genes, 400, replace=False)
remaining = np.setdiff1d(np.arange(n_genes), up_idx)
down_idx = np.random.choice(remaining, 350, replace=False)

log_fold_change[up_idx] = np.random.normal(2.5, 0.8, len(up_idx))
log_fold_change[down_idx] = np.random.normal(-2.5, 0.8, len(down_idx))

significant = np.zeros(n_genes, dtype=bool)
significant[up_idx] = True
significant[down_idx] = True

# Name the four strongest up- and downregulated genes
gene_name = np.full(n_genes, None, dtype=object)
top_up_idx = up_idx[np.argsort(log_fold_change[up_idx])[-4:]]
top_down_idx = down_idx[np.argsort(log_fold_change[down_idx])[:4]]
gene_name[np.concatenate([top_up_idx, top_down_idx])] = ["BRCA1", "TP53", "MYC", "EGFR", "PTEN", "RB1", "APC", "KRAS"]

df = pd.DataFrame({MEAN_EXPR: mean_expression, LOG_FC: log_fold_change, SIGNIFICANT: significant, GENE: gene_name})

# Plot
up = df[df[SIGNIFICANT] & (df[LOG_FC] > 0)]
down = df[df[SIGNIFICANT] & (df[LOG_FC] < 0)]
nonsig = df[~df[SIGNIFICANT]]
labeled = df[df[GENE].notna()]
# Upregulated first, each group from its weakest to its strongest fold change
labeled = labeled.assign(_up=labeled[LOG_FC] > 0).sort_values(["_up", LOG_FC], ascending=[False, True])

# Label offsets (points) alternate left/right and above/below to reduce crowding
label_offsets = [(30, 18), (-42, 15), (30, -18), (-42, -15), (30, -18), (-42, -15), (30, 18), (-42, 15)]

# Canvas: figsize=(8, 4.5) × dpi=400 → 3200×1800 px (hard contract)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Non-significant background cloud
ax.scatter(
    nonsig[MEAN_EXPR],
    nonsig[LOG_FC],
    s=7,
    alpha=0.10,
    color=INK_MUTED,
    edgecolors="none",
    rasterized=True,
    label="Not significant",
    zorder=2,
)

# Downregulated genes
ax.scatter(
    down[MEAN_EXPR],
    down[LOG_FC],
    s=22,
    alpha=0.55,
    color=DOWN_COLOR,
    edgecolors=PAGE_BG,
    linewidth=0.3,
    rasterized=True,
    label=f"Downregulated (n={len(down)})",
    zorder=3,
)

# Upregulated genes
ax.scatter(
    up[MEAN_EXPR],
    up[LOG_FC],
    s=22,
    alpha=0.55,
    color=UP_COLOR,
    edgecolors=PAGE_BG,
    linewidth=0.3,
    rasterized=True,
    label=f"Upregulated (n={len(up)})",
    zorder=3,
)

# Reference lines
ax.axhline(y=0, color=INK, linewidth=1.2, alpha=0.85, zorder=1)
for threshold in (FC_THRESHOLD, -FC_THRESHOLD):
    ax.axhline(y=threshold, color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.45, zorder=1)

# LOESS trend — binned spline approximation over all genes
fit_rows = df.dropna(subset=[MEAN_EXPR, LOG_FC]).sort_values(MEAN_EXPR)
x_sorted = fit_rows[MEAN_EXPR].to_numpy(dtype=float)
y_sorted = fit_rows[LOG_FC].to_numpy(dtype=float)

bin_count = 80
bin_edges = np.linspace(x_sorted.min(), np.percentile(x_sorted, 98), bin_count + 1)
bin_centers, bin_means = [], []
for i in range(bin_count):
    in_bin = (x_sorted >= bin_edges[i]) & (x_sorted < bin_edges[i + 1])
    if in_bin.sum() > 10:
        bin_centers.append((bin_edges[i] + bin_edges[i + 1]) / 2)
        bin_means.append(np.mean(y_sorted[in_bin]))

bin_centers = np.array(bin_centers)
bin_means = np.array(bin_means)
spline = UnivariateSpline(bin_centers, bin_means, s=len(bin_centers) * 0.5)
x_smooth = np.linspace(bin_centers.min(), bin_centers.max(), 200)
y_smooth = spline(x_smooth)
ax.plot(x_smooth, y_smooth, color=TREND_COLOR, linewidth=2.5, alpha=0.85, label="LOESS trend", zorder=4)

# Gene annotations with connector arrows (arrowprops) and background bbox for readability
for (_, gene), (dx, dy) in zip(labeled.iterrows(), label_offsets, strict=False):
    ax.annotate(
        gene[GENE],
        xy=(gene[MEAN_EXPR], gene[LOG_FC]),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        fontstyle="italic",
        color=INK,
        bbox={"facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.85, "pad": 1.5, "boxstyle": "round,pad=0.2"},
        arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.7, "shrinkA": 3, "shrinkB": 3},
        zorder=5,
    )

# Style — font sizes per library guide (3200×1800 canvas)
title = "ma-differential-expression · python · matplotlib · anyplot.ai"
ax.margins(y=0.1)  # headroom so the labels above the top genes clear the title
ax.set_xlabel(MEAN_EXPR, fontsize=10, color=INK)
ax.set_ylabel(LOG_FC, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)

leg = ax.legend(fontsize=7.5, loc="upper right", framealpha=0.9, edgecolor=INK_SOFT, fancybox=False)
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.97, top=0.93, bottom=0.11)

# Save — bbox_inches must stay default (None) to preserve 3200×1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
