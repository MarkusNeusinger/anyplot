""" anyplot.ai
genome-track-multi: Genome Track Viewer
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os

import matplotlib.lines as mlines
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # #009E73 — always first series

# Seaborn theme with Imprint chrome tokens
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
FORWARD = "+"  # strand value that points a gene arrow to the right

# Columns: set these to your table's column names
CHROM = "Chromosome"  # role: chromosome
START = "Start (bp)"  # role: start
END = "End (bp)"  # role: end
TRACK = "Track"  # role: track
FEATURE = "Feature type"  # role: feature_type
VALUE = "Value"  # role: value
STRAND = "Strand"  # role: strand
LABEL = "Label"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("features.csv")
# One row per feature, tracks listed top to bottom: gene exons, coverage bins, variants, regulatory elements.
np.random.seed(42)
region_start, region_end = 55_000, 105_000
genes = [
    ("CDVR2", "+", [(58_000, 60_500), (64_000, 66_000), (70_000, 72_500), (78_000, 82_000)]),
    ("PLKN5", "-", [(86_000, 88_500), (92_000, 94_000), (98_000, 101_000)]),
]
bins = np.arange(region_start, region_end, 100)
depth = np.random.poisson(25, len(bins)).astype(float)
for _, _, exons in genes:
    for exon_start, exon_end in exons:
        in_exon = (bins >= exon_start) & (bins <= exon_end)
        depth[in_exon] += np.random.poisson(40, in_exon.sum())
depth = np.convolve(depth, np.ones(5) / 5, mode="same")
variants = [
    (59_200, "SNP", 95),
    (65_300, "SNP", 78),
    (71_800, "SNP", 88),
    (79_500, "SNP", 42),
    (87_600, "SNP", 91),
    (93_200, "SNP", 65),
    (99_400, "SNP", 85),
    (61_000, "Indel", 72),
    (75_000, "Indel", 55),
    (95_500, "Indel", 80),
]
regulatory = [
    ("Promoter", 56_000, 58_000),
    ("Enhancer", 67_000, 69_500),
    ("Enhancer", 94_500, 97_500),
    ("Promoter", 101_000, 103_000),
]
rows = [("Genes", name, "exon", s, e, np.nan, strand) for name, strand, exons in genes for s, e in exons]
rows += [("Coverage (read depth)", "", "bin", b, b + 100, d, ".") for b, d in zip(bins, depth, strict=True)]
rows += [("Variants (quality)", "", kind, pos, pos + 1, q, ".") for pos, kind, q in variants]
rows += [("Regulatory", "", kind, s, e, np.nan, ".") for kind, s, e in regulatory]
df = pd.DataFrame(rows, columns=[TRACK, LABEL, FEATURE, START, END, VALUE, STRAND])
df[CHROM] = "chr7"

# Plot: reads only df and the constants above
x_pad = 0.02 * (df[END].max() - df[START].min())
x_limits = (df[START].min() - x_pad, df[END].max() + x_pad)
# Tracks run top to bottom in the table's order; a missing track stays an empty panel
track_names = [*df[TRACK].unique(), "", "", "", ""][:4]
exon_df, cov_df, var_df, reg_df = (df[df[TRACK] == track] for track in track_names)

# Colors: genes and coverage take the brand green, then variant and regulatory types continue the Imprint order
var_types = list(var_df[FEATURE].unique())
reg_types = list(reg_df[FEATURE].unique())
var_colors = dict(zip(var_types, IMPRINT_PALETTE[1:], strict=False))
reg_colors = dict(zip(reg_types, IMPRINT_PALETTE[1 + len(var_types) :], strict=False))
var_markers = dict(zip(var_types, ["o", "D", "s", "^"], strict=False))

fig, axes = plt.subplots(4, 1, figsize=(8, 4.5), dpi=400, height_ratios=[2.4, 3, 2, 2.4], facecolor=PAGE_BG)
fig.subplots_adjust(hspace=0.06, left=0.14, right=0.97, top=0.92, bottom=0.10)

title = "genome-track-multi · python · seaborn · anyplot.ai"
n = len(title)
title_fs = round(12 * 67 / n) if n > 67 else 12
fig.suptitle(title, fontsize=title_fs, fontweight="medium", color=INK, y=0.97)

# -- Track 1: Gene annotations --
ax_gene = axes[0]
ax_gene.set_facecolor(PAGE_BG)
gene_names = exon_df[LABEL].unique()
ax_gene.set_ylim(-1.5, 1.2 * (len(gene_names) - 1) + 1.3)
for i, name in enumerate(gene_names):
    exons = exon_df[exon_df[LABEL] == name]
    gene_start, gene_end = exons[START].min(), exons[END].max()
    strand = exons[STRAND].iloc[0]
    y_center = 1.2 * i
    ax_gene.plot([gene_start, gene_end], [y_center, y_center], color=BRAND, linewidth=1.5, solid_capstyle="butt")
    for _, exon in exons.iterrows():
        rect = mpatches.Rectangle(
            (exon[START], y_center - 0.35),
            exon[END] - exon[START],
            0.7,
            facecolor=BRAND,
            edgecolor=PAGE_BG,
            linewidth=0.8,
        )
        ax_gene.add_patch(rect)
    direction = 1 if strand == FORWARD else -1
    arrow_x = gene_end + 800 if direction > 0 else gene_start - 800
    arrow_dx = 1_200 * direction
    ax_gene.annotate(
        "",
        xy=(arrow_x + arrow_dx, y_center),
        xytext=(arrow_x, y_center),
        arrowprops={"arrowstyle": "->", "color": BRAND, "lw": 1.5},
    )
    label_x = gene_end + 2_500 if direction > 0 else gene_start - 2_500
    ax_gene.text(
        label_x,
        y_center,
        f"{name} ({strand})",
        fontsize=8,
        fontweight="bold",
        color=BRAND,
        va="center",
        ha="left" if direction > 0 else "right",
    )
ax_gene.set_xlim(x_limits)
ax_gene.set_ylabel(track_names[0], fontsize=10, fontweight="medium", color=INK)
ax_gene.set_yticks([])
ax_gene.set_xticks([])
sns.despine(ax=ax_gene, left=True, bottom=True)

# -- Track 2: Coverage (seaborn lineplot with filled area) --
ax_cov = axes[1]
ax_cov.set_facecolor(ELEVATED_BG)
sns.lineplot(data=cov_df, x=START, y=VALUE, color=BRAND, linewidth=1.2, ax=ax_cov)
ax_cov.fill_between(cov_df[START], cov_df[VALUE], alpha=0.3, color=BRAND)
ax_cov.set_xlim(x_limits)
ax_cov.set_ylabel(track_names[1].replace(" (", "\n("), fontsize=10, fontweight="medium", color=INK)
ax_cov.set_ylim(0, (cov_df[VALUE].max() if len(cov_df) else 1) * 1.15)
ax_cov.set_xlabel("")
ax_cov.set_xticks([])
ax_cov.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax_cov.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
sns.despine(ax=ax_cov, bottom=True)

# -- Track 3: Variants — stems plus a seaborn scatterplot with hue, style and size encoding --
ax_var = axes[2]
ax_var.set_facecolor(PAGE_BG)
ax_var.vlines(
    var_df[START], 0, var_df[VALUE], colors=var_df[FEATURE].map(var_colors).tolist(), linewidth=1.2, alpha=0.6
)
# size=VALUE encodes confidence as marker area — a distinctive seaborn feature
sns.scatterplot(
    data=var_df,
    x=START,
    y=VALUE,
    hue=FEATURE,
    style=FEATURE,
    size=VALUE,
    sizes=(60, 200),
    markers=var_markers,
    palette=var_colors,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    zorder=3,
    ax=ax_var,
    legend=False,
)
var_handles = [
    mlines.Line2D(
        [], [], color=var_colors[t], marker=var_markers[t], markersize=6, linewidth=0, markeredgecolor=PAGE_BG, label=t
    )
    for t in var_types
]
ax_var.legend(
    handles=var_handles, fontsize=8, loc="upper right", framealpha=0.85, facecolor=ELEVATED_BG, edgecolor=INK_SOFT
)
ax_var.set_xlim(x_limits)
ax_var.set_ylabel(track_names[2].replace(" (", "\n("), fontsize=10, fontweight="medium", color=INK)
ax_var.set_ylim(0, (var_df[VALUE].max() if len(var_df) else 1) * 1.2)
ax_var.set_xlabel("")
ax_var.set_xticks([])
ax_var.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax_var.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
sns.despine(ax=ax_var, bottom=True)

# -- Track 4: Regulatory elements --
ax_reg = axes[3]
ax_reg.set_facecolor(ELEVATED_BG)
ax_reg.set_ylim(-0.5, 1.5)
for _, reg in reg_df.iterrows():
    rect = mpatches.Rectangle(
        (reg[START], 0.15),
        reg[END] - reg[START],
        0.7,
        facecolor=reg_colors[reg[FEATURE]],
        edgecolor=PAGE_BG,
        linewidth=0.8,
        alpha=0.9,
    )
    ax_reg.add_patch(rect)
reg_handles = [mpatches.Patch(color=reg_colors[t], label=t) for t in reg_types]
ax_reg.legend(
    handles=reg_handles,
    fontsize=8,
    loc="upper center",
    bbox_to_anchor=(0.53, 0.98),
    ncol=max(len(reg_handles), 1),
    framealpha=0.85,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
ax_reg.set_xlim(x_limits)
ax_reg.set_ylabel(track_names[3], fontsize=10, fontweight="medium", color=INK)
ax_reg.set_yticks([])
sns.despine(ax=ax_reg, left=True)

# Shared x-axis — shown on bottom track only
ax_reg.set_xlabel(f"Genomic Position ({df[CHROM].iloc[0]})", fontsize=10, color=INK)
ax_reg.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax_reg.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x / 1000:.0f}kb"))

# Save — bbox_inches must stay default (None) to preserve exact 3200×1800
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
