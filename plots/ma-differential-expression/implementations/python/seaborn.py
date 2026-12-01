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
LFC_THRESHOLD = 1  # 2-fold change on the log2 scale
P_THRESHOLD = 0.05  # significance cut-off for the adjusted p-value
STATUS_ORDER = ["Not significant", "Significant", "Up-regulated", "Down-regulated"]
STATUS_COLORS = dict(zip(STATUS_ORDER, [NSIG_COLOR, SIG_COLOR, UP_COLOR, DOWN_COLOR], strict=True))
STATUS_SIZES = dict(zip(STATUS_ORDER, [6, 18, 20, 20], strict=True))

# Columns: set these to your table's column names
MEAN_EXPR = "Mean Expression (A)"  # role: mean_expression
LFC = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant (p < 0.05)"  # role: significant
GENE_NAME = "Gene name"  # role: gene_name
STATUS = "Status"  # role: extra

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

is_significant = p_values < P_THRESHOLD

# Example gene names: the strongest hit in each of six equal slices of the expression range
gene_names = [None] * n_genes
top_gene_labels = ["BRCA1", "TP53", "MYC", "EGFR", "VEGFA", "IL6"]
hit_indices = np.where(is_significant & (np.abs(log_fold_change) > LFC_THRESHOLD))[0]
hit_expr = mean_expression[hit_indices]
hit_abs_lfc = np.abs(log_fold_change[hit_indices])
expr_edges = np.linspace(hit_expr.min(), hit_expr.max() + 0.01, len(top_gene_labels) + 1)
named = []
for b in range(len(top_gene_labels)):
    in_bin = (hit_expr >= expr_edges[b]) & (hit_expr < expr_edges[b + 1])
    if not np.any(in_bin):
        continue
    bin_idx = np.where(in_bin)[0]
    named.append(hit_indices[bin_idx[np.argmax(hit_abs_lfc[bin_idx])]])
for i, idx in enumerate(named):
    gene_names[idx] = top_gene_labels[i]

df = pd.DataFrame(
    {MEAN_EXPR: mean_expression, LFC: log_fold_change, SIGNIFICANT: is_significant, GENE_NAME: gene_names}
)

# Plot
status = np.where(
    ~df[SIGNIFICANT].fillna(False).astype(bool),
    STATUS_ORDER[0],
    np.where(
        df[LFC] > LFC_THRESHOLD, STATUS_ORDER[2], np.where(df[LFC] < -LFC_THRESHOLD, STATUS_ORDER[3], STATUS_ORDER[1])
    ),
)
df[STATUS] = pd.Categorical(status, categories=STATUS_ORDER)

# LOESS on all genes (for annotation placement) and a bootstrap CI on a 2k subsample
x_all = df[MEAN_EXPR].values
y_all = df[LFC].values
sort_full = np.argsort(x_all)
x_sorted, y_sorted = x_all[sort_full], y_all[sort_full]
loess_full = sm_lowess(y_sorted, x_sorted, frac=0.3, delta=0.01 * np.ptp(x_sorted), return_sorted=True)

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
ax.fill_between(x_grid, ci_lo, ci_hi, color=LOESS_COLOR, alpha=0.12, zorder=1, label="95% CI")

# Reference lines: no change and the two fold-change thresholds
ax.axhline(y=0, color=INK_SOFT, linewidth=1.5, alpha=0.6, zorder=2)
for level in (LFC_THRESHOLD, -LFC_THRESHOLD):
    ax.axhline(y=level, color=THRESHOLD_COLOR, linewidth=1.2, linestyle="--", alpha=0.85, zorder=2)

# Background layer: all genes, small + transparent for density
sns.scatterplot(
    data=df,
    x=MEAN_EXPR,
    y=LFC,
    hue=STATUS,
    hue_order=STATUS_ORDER,
    palette=STATUS_COLORS,
    size=STATUS,
    sizes=STATUS_SIZES,
    alpha=0.3,
    edgecolor="none",
    legend="full",
    ax=ax,
)

# Emphasis layer: DE genes with subtle edge for definition
de_data = df[df[STATUS].isin(STATUS_ORDER[2:])]
sns.scatterplot(
    data=de_data,
    x=MEAN_EXPR,
    y=LFC,
    hue=STATUS,
    hue_order=STATUS_ORDER[2:],
    palette=STATUS_COLORS,
    s=20,
    alpha=0.6,
    edgecolor=ELEVATED_BG,
    linewidth=0.3,
    legend=False,
    ax=ax,
)

# Threshold annotations
x_lbl = ax.get_xlim()[1] * 0.97
fold = 2**LFC_THRESHOLD
ax.text(
    x_lbl, LFC_THRESHOLD + 0.12, f"{fold:g}-fold ↑", fontsize=8, color=THRESHOLD_COLOR, ha="right", fontstyle="italic"
)
ax.text(
    x_lbl, -LFC_THRESHOLD - 0.28, f"{fold:g}-fold ↓", fontsize=8, color=THRESHOLD_COLOR, ha="right", fontstyle="italic"
)

# LOESS smoothing curve of all genes, same fit as the CI band
sns.lineplot(
    x=loess_full[:, 0], y=loess_full[:, 1], color=LOESS_COLOR, linewidth=2.0, alpha=0.9, label="LOESS trend", ax=ax
)

# In-plot annotation foregrounding the key finding: flat LOESS = no expression bias
x_annot = float(np.percentile(x_all, 99.7))
y_annot = float(np.interp(x_annot, loess_full[:, 0], loess_full[:, 1]))
ax.text(
    x_annot,
    y_annot + 0.4,
    "No expression bias",
    fontsize=8,
    fontstyle="italic",
    color=INK_MUTED,
    ha="right",
    va="bottom",
)

# Gene labels with thin arrowheads
labeled = df[df[GENE_NAME].notna()]
median_expr = df[MEAN_EXPR].median()
label_positions = []
for _, row in labeled.iterrows():
    x_val = row[MEAN_EXPR]
    y_val = row[LFC]
    y_off = -24 if y_val > 0 else 24
    x_off = 20 if x_val < median_expr else -20
    for px, py in label_positions:
        if abs(x_val - px) < 2 and abs(y_val - py) < 1:
            y_off = y_off + (30 if y_off > 0 else -30)
            break
    label_positions.append((x_val, y_val))
    ax.annotate(
        row[GENE_NAME],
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

# Style
sns.despine(ax=ax)
ax.set_xlabel(MEAN_EXPR, fontsize=10, color=INK)
ax.set_ylabel(LFC, fontsize=10, color=INK)
ax.set_title(
    "ma-differential-expression · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=10, color=INK
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)

# One legend: the status entries seaborn drew plus the LOESS curve and its CI band
status_legend = ax.get_legend()
handles = list(status_legend.legend_handles)
labels = [t.get_text() for t in status_legend.get_texts()]
extra = {lab: h for h, lab in zip(*ax.get_legend_handles_labels(), strict=True) if lab not in labels}
ax.legend(
    handles + list(extra.values()),
    labels + list(extra),
    loc="lower right",
    fontsize=8,
    framealpha=0.92,
    title="Gene Status",
    title_fontsize=8,
)

fig.subplots_adjust(left=0.10, right=0.97, top=0.91, bottom=0.13)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
