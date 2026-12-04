"""anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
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
FC_THRESHOLD = 1.0  # log2 fold change of a 2-fold change
ALPHA_LEVEL = 0.05  # significance level of the adjusted p value

# Columns: set these to your table's column names
MEAN_EXPR = "Mean Expression (A)"  # role: mean_expression
LOG_FC = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant (adjusted p < 0.05)"  # role: significant
GENE = "Gene"  # role: gene_name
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

# Gene names for the strongest hit in each slice of the expression range
gene_names = [None] * n_genes
top_gene_labels = ["BRCA1", "TP53", "MYC", "EGFR", "VEGFA", "IL6"]
sig_de_indices = np.where((p_values < ALPHA_LEVEL) & (np.abs(log_fold_change) > FC_THRESHOLD))[0]
sig_de_expr = mean_expression[sig_de_indices]
sig_de_abs_lfc = np.abs(log_fold_change[sig_de_indices])
expr_edges = np.linspace(sig_de_expr.min(), sig_de_expr.max() + 0.01, len(top_gene_labels) + 1)
top_sig = []
for b in range(len(top_gene_labels)):
    in_bin = (sig_de_expr >= expr_edges[b]) & (sig_de_expr < expr_edges[b + 1])
    if not np.any(in_bin):
        continue
    bin_idx = np.where(in_bin)[0]
    top_sig.append(sig_de_indices[bin_idx[np.argmax(sig_de_abs_lfc[bin_idx])]])
for name, idx in zip(top_gene_labels, top_sig, strict=False):
    gene_names[idx] = name

df = pd.DataFrame(
    {MEAN_EXPR: mean_expression, LOG_FC: log_fold_change, SIGNIFICANT: p_values < ALPHA_LEVEL, GENE: gene_names}
)

# Plot: reads only df and the constants above
STATUS_ORDER = ["Not significant", "Significant", "Up-regulated", "Down-regulated"]
df[STATUS] = pd.Categorical(
    np.select(
        [~df[SIGNIFICANT].fillna(False).to_numpy(dtype=bool), df[LOG_FC] > FC_THRESHOLD, df[LOG_FC] < -FC_THRESHOLD],
        ["Not significant", "Up-regulated", "Down-regulated"],
        default="Significant",
    ),
    categories=STATUS_ORDER,
)
status_palette = dict(zip(STATUS_ORDER, [NSIG_COLOR, SIG_COLOR, UP_COLOR, DOWN_COLOR], strict=True))
point_sizes = {"Significant": 14, "Up-regulated": 20, "Down-regulated": 20}
BG_ALPHA, FG_ALPHA = 0.3, 0.6

# LOESS + bootstrap CI (seaborn computes no CI band for lowess)
sort_full = np.argsort(df[MEAN_EXPR].to_numpy())
x_sorted = df[MEAN_EXPR].to_numpy()[sort_full]
y_sorted = df[LOG_FC].to_numpy()[sort_full]
loess_full = sm_lowess(y_sorted, x_sorted, frac=0.3, delta=0.005 * np.ptp(x_sorted), return_sorted=True)

rng_boot = np.random.default_rng(0)
sub_idx = np.sort(rng_boot.choice(len(x_sorted), min(2000, len(x_sorted)), replace=False))
xs_b, ys_b = x_sorted[sub_idx], y_sorted[sub_idx]
x_grid = np.linspace(xs_b[0], xs_b[-1], 200)

n_boot = 80
boot_curves = np.empty((n_boot, len(x_grid)))
for bi in range(n_boot):
    ri = rng_boot.integers(0, len(xs_b), len(xs_b))
    xr, yr = xs_b[ri], ys_b[ri]
    s = np.argsort(xr)
    lw = sm_lowess(yr[s], xr[s], frac=0.3, return_sorted=True)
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
for level in (FC_THRESHOLD, -FC_THRESHOLD):
    ax.axhline(y=level, color=THRESHOLD_COLOR, linewidth=1.2, linestyle="--", alpha=0.85, zorder=2)

# Background layer: non-significant genes, small and transparent for density
sns.scatterplot(
    data=df[df[STATUS] == STATUS_ORDER[0]],
    x=MEAN_EXPR,
    y=LOG_FC,
    color=NSIG_COLOR,
    s=6,
    alpha=BG_ALPHA,
    edgecolor="none",
    ax=ax,
)

# Emphasis layer: significant genes drawn on top of the gray mass, edged for definition
sns.scatterplot(
    data=df[df[STATUS] != STATUS_ORDER[0]],
    x=MEAN_EXPR,
    y=LOG_FC,
    hue=STATUS,
    hue_order=STATUS_ORDER[1:],
    palette=status_palette,
    size=STATUS,
    sizes=point_sizes,
    size_order=STATUS_ORDER[1:],
    alpha=FG_ALPHA,
    edgecolor=ELEVATED_BG,
    linewidth=0.3,
    legend=False,
    ax=ax,
)

# Threshold labels: x in axes fractions, y at the threshold, in readable ink
for sign, text, offset in ((1, "2-fold ↑", 0.12), (-1, "2-fold ↓", -0.28)):
    ax.text(
        0.97,
        sign * FC_THRESHOLD + offset,
        text,
        transform=ax.get_yaxis_transform(),
        fontsize=8,
        color=INK_MUTED,
        ha="right",
        fontstyle="italic",
    )

# LOESS smoothing curve (lowess curve drawn with sns.lineplot)
sns.lineplot(x=loess_full[:, 0], y=loess_full[:, 1], color=LOESS_COLOR, linewidth=2.0, alpha=0.9, ax=ax)

# In-plot annotation foregrounding the key finding: flat LOESS = no expression bias
x_annot = float(df[MEAN_EXPR].max() * 0.82)
y_annot = float(np.interp(x_annot, loess_full[:, 0], loess_full[:, 1]))
ax.text(
    x_annot,
    y_annot + 0.45,
    "No expression bias",
    fontsize=8,
    fontstyle="italic",
    color=INK_SOFT,
    ha="right",
    va="bottom",
    zorder=6,
)

# Room above and below the cloud for the gene labels
y_lo, y_hi = df[LOG_FC].min(), df[LOG_FC].max()
y_pad = 0.18 * (y_hi - y_lo)
ax.set_ylim(y_lo - y_pad, y_hi + y_pad)

# Gene labels placed outward, away from the dense cloud
labeled = df[df[GENE].notna()]
x_median = df[MEAN_EXPR].median()
label_positions = []
for _, row in labeled.iterrows():
    x_val, y_val = row[MEAN_EXPR], row[LOG_FC]
    y_off = 34 if y_val > 0 else -34
    x_off = 28 if x_val < x_median else -28
    for px, py in label_positions:
        if abs(x_val - px) < 2 and abs(y_val - py) < 1:
            y_off = y_off + (30 if y_off > 0 else -30)
            break
    label_positions.append((x_val, y_val))
    ax.annotate(
        row[GENE],
        xy=(x_val, y_val),
        xytext=(x_off, y_off),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=INK,
        arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 0.6, "connectionstyle": "arc3,rad=0.15"},
        bbox={
            "boxstyle": "round,pad=0.2",
            "facecolor": ELEVATED_BG,
            "edgecolor": INK_SOFT,
            "alpha": 0.92,
            "linewidth": 0.4,
        },
    )

# Legend: glyphs match the drawn marks (alpha, edge) and key every encoded element
legend_handles = [
    Line2D(
        [],
        [],
        marker="o",
        linestyle="",
        markersize=np.sqrt(6 if status == "Not significant" else point_sizes[status]) + 2,
        markerfacecolor=status_palette[status],
        markeredgecolor="none" if status == "Not significant" else ELEVATED_BG,
        markeredgewidth=0.3,
        alpha=BG_ALPHA if status == "Not significant" else FG_ALPHA,
        label=status,
    )
    for status in STATUS_ORDER
]
legend_handles += [
    Line2D([], [], color=LOESS_COLOR, linewidth=2.0, alpha=0.9, label="LOESS trend"),
    Patch(facecolor=LOESS_COLOR, alpha=0.12, label="95% CI"),
]
ax.legend(handles=legend_handles, title=STATUS, loc="lower right", fontsize=8, title_fontsize=8, framealpha=0.92)

# Style
sns.despine(ax=ax)
ax.set_xlabel(MEAN_EXPR, fontsize=10, color=INK)
ax.set_ylabel(LOG_FC, fontsize=10, color=INK)
ax.set_title(
    "ma-differential-expression · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=10, color=INK
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)

fig.subplots_adjust(left=0.10, right=0.97, top=0.91, bottom=0.13)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
