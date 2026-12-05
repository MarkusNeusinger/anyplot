""" anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-05
"""

import os
import sys


# Remove the script's own directory from sys.path so that sibling files
# (matplotlib.py, seaborn.py, etc.) don't shadow installed packages.
try:
    _here = os.path.realpath(os.path.dirname(__file__))
except NameError:
    _here = os.path.realpath(os.getcwd())
sys.path = [p for p in sys.path if p and os.path.realpath(p) != _here]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from statsmodels.nonparametric.smoothers_lowess import lowess as sm_lowess


THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / caution (outside categorical pool)

# Semantic mapping: up=green (positive/gain), down=matte-red (loss/negative)
UP_COLOR = IMPRINT_PALETTE[0]  # #009E73 — first Imprint series, semantically "positive/up"
SIG_COLOR = IMPRINT_PALETTE[1]  # #C475FD lavender — significant but sub-threshold fold change
DOWN_COLOR = IMPRINT_PALETTE[4]  # #AE3030 matte red — semantic anchor for loss/negative
NSIG_COLOR = INK_MUTED  # theme-adaptive muted gray for background noise
LOESS_COLOR = IMPRINT_PALETTE[2]  # #4467A3 blue — trend overlay
THRESHOLD_COLOR = ANYPLOT_AMBER  # #DDCC77 — caution/threshold lines

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
FC_THRESHOLD = 1.0  # |log2 fold change| of a 2-fold change
P_THRESHOLD = 0.05  # significance cut-off for the (adjusted) p-value
NOT_SIG, SIG, UP, DOWN = "Not significant", "Significant", "Up-regulated", "Down-regulated"
STATUS_ORDER = [NOT_SIG, SIG, UP, DOWN]
STATUS_COLORS = {NOT_SIG: NSIG_COLOR, SIG: SIG_COLOR, UP: UP_COLOR, DOWN: DOWN_COLOR}

# Columns: set these to your table's column names
MEAN_EXPR = "Mean Expression (A)"  # role: mean_expression
LFC = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant (adj. p < 0.05)"  # role: significant
GENE = "Gene name"  # role: gene_name
STATUS = "Gene Status"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("de_results.csv")
np.random.seed(42)
n_genes = 15000

mean_expression = np.random.exponential(scale=3, size=n_genes) + 1
log_fold_change = np.random.normal(0, 0.5, n_genes)

n_de = int(n_genes * 0.08)
de_indices = np.random.choice(n_genes, n_de, replace=False)
log_fold_change[de_indices] += np.random.choice([-1, 1], n_de) * np.random.uniform(1.5, 4, n_de)

p_values = np.ones(n_genes)
p_values[de_indices] = 10 ** (-np.random.uniform(2, 10, n_de))
p_values[~np.isin(np.arange(n_genes), de_indices)] = np.random.uniform(0.01, 1.0, n_genes - n_de)
significant = p_values < P_THRESHOLD

# Name the strongest hit in each slice of the expression range
top_gene_labels = ["BRCA1", "TP53", "MYC", "EGFR", "VEGFA", "IL6"]
gene_names = [None] * n_genes
hit_idx = np.where(significant & (np.abs(log_fold_change) > FC_THRESHOLD))[0]
hit_expr = mean_expression[hit_idx]
hit_abs_lfc = np.abs(log_fold_change[hit_idx])
slice_edges = np.linspace(hit_expr.min(), hit_expr.max() + 0.01, len(top_gene_labels) + 1)
named = []
for b in range(len(top_gene_labels)):
    in_slice = np.where((hit_expr >= slice_edges[b]) & (hit_expr < slice_edges[b + 1]))[0]
    if len(in_slice):
        named.append(hit_idx[in_slice[np.argmax(hit_abs_lfc[in_slice])]])
for name, idx in zip(top_gene_labels, named, strict=False):
    gene_names[idx] = name

df = pd.DataFrame({MEAN_EXPR: mean_expression, LFC: log_fold_change, SIGNIFICANT: significant, GENE: gene_names})

# Plot: reads only df and the constants above
df[STATUS] = pd.Categorical(
    np.where(
        ~df[SIGNIFICANT].fillna(False).astype(bool),
        NOT_SIG,
        np.where(df[LFC] > FC_THRESHOLD, UP, np.where(df[LFC] < -FC_THRESHOLD, DOWN, SIG)),
    ),
    categories=STATUS_ORDER,
)

# Bootstrap CI band for the LOESS curve (seaborn computes no CI for lowess), on a 2k subsample for speed
order = np.argsort(df[MEAN_EXPR].to_numpy())
x_sorted = df[MEAN_EXPR].to_numpy()[order]
y_sorted = df[LFC].to_numpy()[order]

rng_boot = np.random.default_rng(0)
sub_idx = np.sort(rng_boot.choice(len(x_sorted), min(2000, len(x_sorted)), replace=False))
xs_b, ys_b = x_sorted[sub_idx], y_sorted[sub_idx]
x_grid = np.linspace(xs_b[0], xs_b[-1], 200)

n_boot = 80
boot_curves = np.empty((n_boot, len(x_grid)))
for bi in range(n_boot):
    ri = rng_boot.integers(0, len(xs_b), len(xs_b))
    s = np.argsort(xs_b[ri])
    lw = sm_lowess(ys_b[ri][s], xs_b[ri][s], frac=0.3, return_sorted=True)
    boot_curves[bi] = np.interp(x_grid, lw[:, 0], lw[:, 1])
ci_lo = np.percentile(boot_curves, 2.5, axis=0)
ci_hi = np.percentile(boot_curves, 97.5, axis=0)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.patch.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

# LOESS 95% CI band drawn first so data points render on top
ax.fill_between(x_grid, ci_lo, ci_hi, color=LOESS_COLOR, alpha=0.12, zorder=1)

# Reference lines
ax.axhline(y=0, color=INK_SOFT, linewidth=1.5, alpha=0.6, zorder=2)
for sign in (1, -1):
    ax.axhline(y=sign * FC_THRESHOLD, color=THRESHOLD_COLOR, linewidth=1.2, linestyle="--", alpha=0.85, zorder=2)

# Background layer: the non-significant genes, small + transparent for density
sns.scatterplot(
    data=df[df[STATUS] == NOT_SIG],
    x=MEAN_EXPR,
    y=LFC,
    color=NSIG_COLOR,
    s=6,
    alpha=0.3,
    edgecolor="none",
    legend=False,
    ax=ax,
)

# Emphasis layer on top: significant genes, so the gray mass never buries them
hits = df[df[STATUS] != NOT_SIG]
present = [s for s in STATUS_ORDER if s in set(hits[STATUS])]
sns.scatterplot(
    data=hits,
    x=MEAN_EXPR,
    y=LFC,
    hue=STATUS,
    hue_order=present,
    palette=STATUS_COLORS,
    s=20,
    alpha=0.6,
    edgecolor=ELEVATED_BG,
    linewidth=0.3,
    legend=False,
    ax=ax,
)

# LOESS smoothing curve (seaborn-distinctive lowess via regplot)
sns.regplot(
    data=df,
    x=MEAN_EXPR,
    y=LFC,
    lowess=True,
    scatter=False,
    line_kws={"color": LOESS_COLOR, "linewidth": 2.0, "alpha": 0.9},
    ax=ax,
)

# Threshold labels: just clear of their dashed lines, on a theme text token
for sign, text, va, dy in ((1, "2-fold ↑", "bottom", 3), (-1, "2-fold ↓", "top", -3)):
    ax.annotate(
        text,
        xy=(0.985, sign * FC_THRESHOLD),
        xycoords=ax.get_yaxis_transform(),
        xytext=(0, dy),
        textcoords="offset points",
        fontsize=8,
        fontstyle="italic",
        color=INK_MUTED,
        ha="right",
        va=va,
    )

# Headroom so gene labels sit in empty space beyond the data
lfc_lo, lfc_hi = df[LFC].min(), df[LFC].max()
pad = 0.12 * (lfc_hi - lfc_lo)
ax.set_ylim(lfc_lo - pad, lfc_hi + pad)

# Gene labels: boxes sit outward of their point (above up, below down), away from the cloud
x_mid = df[MEAN_EXPR].median()
for _, row in df[df[GENE].notna()].iterrows():
    x_off = 22 if row[MEAN_EXPR] < x_mid else -22
    y_off = 22 if row[LFC] > 0 else -22
    ax.annotate(
        row[GENE],
        xy=(row[MEAN_EXPR], row[LFC]),
        xytext=(x_off, y_off),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=INK,
        ha="center",
        va="center",
        arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 0.6, "connectionstyle": "arc3,rad=0.15"},
        bbox={
            "boxstyle": "round,pad=0.2",
            "facecolor": ELEVATED_BG,
            "edgecolor": INK_SOFT,
            "alpha": 0.92,
            "linewidth": 0.4,
        },
    )

# Legend: glyphs match the drawn marks (alpha, edge), plus the LOESS curve and its CI band
handles = [
    Line2D(
        [],
        [],
        marker="o",
        linestyle="",
        markersize=4 if s == NOT_SIG else 5,
        markerfacecolor=STATUS_COLORS[s],
        markeredgecolor="none" if s == NOT_SIG else ELEVATED_BG,
        markeredgewidth=0.3,
        alpha=0.5 if s == NOT_SIG else 0.8,
        label=s,
    )
    for s in STATUS_ORDER
    if s in set(df[STATUS])
]
handles.append(Line2D([], [], color=LOESS_COLOR, linewidth=2.0, label="LOESS trend"))
handles.append(Patch(facecolor=LOESS_COLOR, alpha=0.25, label="95% CI"))
ax.legend(handles=handles, loc="lower right", fontsize=8, title=STATUS, title_fontsize=8, framealpha=0.92)

# Style
sns.despine(ax=ax)
ax.set_xlabel(MEAN_EXPR, fontsize=10, color=INK)
ax.set_ylabel(LFC, fontsize=10, color=INK)
ax.set_title(
    "ma-differential-expression · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=10, color=INK
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)

fig.subplots_adjust(left=0.10, right=0.97, top=0.91, bottom=0.13)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
