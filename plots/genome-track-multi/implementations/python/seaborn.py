"""anyplot.ai
genome-track-multi: Genome Track Viewer
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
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
FORWARD_STRAND = "+"
GENE_ROW_GAP = 1.2  # vertical distance between gene rows in the gene track
WINDOW_PAD = 1_000  # bp of padding on both sides of the region
MARKER_SHAPES = ["o", "D", "s", "^"]

CHROM = "chromosome"  # role: chromosome
START = "start"  # role: start
END = "end"  # role: end
TRACK = "track"  # role: track
FEATURE_TYPE = "feature_type"  # role: feature_type
VALUE = "value"  # role: value
STRAND = "strand"  # role: strand
LABEL = "label"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("features.csv")
np.random.seed(42)
exons = [
    ("GENEA", "+", 58_000, 60_500),
    ("GENEA", "+", 64_000, 66_000),
    ("GENEA", "+", 70_000, 72_500),
    ("GENEA", "+", 78_000, 82_000),
    ("GENEB", "-", 86_000, 88_500),
    ("GENEB", "-", 92_000, 94_000),
    ("GENEB", "-", 98_000, 101_000),
]
# RNA-seq read depth in 100 bp bins, with exon-correlated peaks
bins = np.arange(55_000, 105_000, 100)
depth = np.random.poisson(25, len(bins)).astype(float)
for _, _, exon_start, exon_end in exons:
    mask = (bins >= exon_start) & (bins <= exon_end)
    depth[mask] += np.random.poisson(40, mask.sum())
depth = np.convolve(depth, np.ones(5) / 5, mode="same")
# Variants: SNPs and indels with GATK quality scores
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
# Regulatory elements from ChIP-seq peaks
regulatory = [
    ("Promoter", 56_000, 58_000),
    ("Enhancer", 67_000, 69_500),
    ("Promoter", 84_000, 86_000),
    ("Enhancer", 94_500, 97_500),
]
df = pd.concat(
    [
        pd.DataFrame(
            {
                START: [e[2] for e in exons],
                END: [e[3] for e in exons],
                TRACK: "genes",
                FEATURE_TYPE: "exon",
                VALUE: np.nan,
                STRAND: [e[1] for e in exons],
                LABEL: [e[0] for e in exons],
            }
        ),
        pd.DataFrame(
            {START: bins, END: bins + 100, TRACK: "coverage", FEATURE_TYPE: "bin", VALUE: depth, STRAND: ".", LABEL: ""}
        ),
        pd.DataFrame(
            {
                START: [v[0] for v in variants],
                END: [v[0] + 1 for v in variants],
                TRACK: "variants",
                FEATURE_TYPE: [v[1] for v in variants],
                VALUE: [v[2] for v in variants],
                STRAND: ".",
                LABEL: "",
            }
        ),
        pd.DataFrame(
            {
                START: [r[1] for r in regulatory],
                END: [r[2] for r in regulatory],
                TRACK: "regulatory",
                FEATURE_TYPE: [r[0] for r in regulatory],
                VALUE: np.nan,
                STRAND: ".",
                LABEL: "",
            }
        ),
    ],
    ignore_index=True,
)
df[CHROM] = "chr7"

# Plot
chrom = df[CHROM].iloc[0]
x_min, x_max = df[START].min() - WINDOW_PAD, df[END].max() + WINDOW_PAD
gene_df, coverage_df, variant_df, reg_df = (g for _, g in df.groupby(TRACK, sort=False))
gene_color = BRAND  # first series
variant_types = list(variant_df[FEATURE_TYPE].unique())
variant_colors = dict(zip(variant_types, IMPRINT_PALETTE[1:], strict=False))
variant_markers = dict(zip(variant_types, MARKER_SHAPES, strict=False))
reg_types = list(reg_df[FEATURE_TYPE].unique())
reg_colors = dict(zip(reg_types, IMPRINT_PALETTE[4:], strict=False))

# Canvas: landscape 3200×1800, 4 stacked tracks
fig, axes = plt.subplots(4, 1, figsize=(8, 4.5), dpi=400, height_ratios=[2.5, 3, 2, 1.8], facecolor=PAGE_BG)
fig.subplots_adjust(hspace=0.06, left=0.14, right=0.97, top=0.92, bottom=0.10)

title = "genome-track-multi · python · seaborn · anyplot.ai"
n = len(title)
title_fs = round(12 * 67 / n) if n > 67 else 12
fig.suptitle(title, fontsize=title_fs, fontweight="medium", color=INK, y=0.97)

# -- Track 1: Gene annotations --
ax_gene = axes[0]
ax_gene.set_facecolor(PAGE_BG)
n_genes = gene_df[LABEL].nunique()
ax_gene.set_ylim(-1.5, GENE_ROW_GAP * (n_genes - 1) + 1.3)
ax_gene.set_xlim(x_min, x_max)

for i, (name, exons_df) in enumerate(gene_df.groupby(LABEL, sort=False)):
    y_center = GENE_ROW_GAP * i
    strand = exons_df[STRAND].iloc[0]
    gene_start, gene_end = exons_df[START].min(), exons_df[END].max()
    ax_gene.plot([gene_start, gene_end], [y_center, y_center], color=gene_color, linewidth=1.5, solid_capstyle="butt")
    for exon_start, exon_end in zip(exons_df[START], exons_df[END], strict=False):
        rect = mpatches.Rectangle(
            (exon_start, y_center - 0.35),
            exon_end - exon_start,
            0.7,
            facecolor=gene_color,
            edgecolor=PAGE_BG,
            linewidth=0.8,
        )
        ax_gene.add_patch(rect)
    arrow_x = gene_end + 800 if strand == FORWARD_STRAND else gene_start - 800
    arrow_dx = 1_200 if strand == FORWARD_STRAND else -1_200
    ax_gene.annotate(
        "",
        xy=(arrow_x + arrow_dx, y_center),
        xytext=(arrow_x, y_center),
        arrowprops={"arrowstyle": "->", "color": gene_color, "lw": 1.5},
    )
    label_x = gene_end + 2_500 if strand == FORWARD_STRAND else gene_start - 2_500
    ha = "left" if strand == FORWARD_STRAND else "right"
    ax_gene.text(
        label_x, y_center, f"{name} ({strand})", fontsize=8, fontweight="bold", color=gene_color, va="center", ha=ha
    )

ax_gene.set_ylabel("Genes", fontsize=10, fontweight="medium", color=INK)
ax_gene.set_yticks([])
ax_gene.set_xticks([])
sns.despine(ax=ax_gene, left=True, bottom=True)

# -- Track 2: Coverage (seaborn lineplot with filled area) --
ax_cov = axes[1]
ax_cov.set_facecolor(ELEVATED_BG)
sns.lineplot(data=coverage_df, x=START, y=VALUE, color=gene_color, linewidth=1.2, ax=ax_cov)
ax_cov.fill_between(coverage_df[START], coverage_df[VALUE], alpha=0.3, color=gene_color)
ax_cov.set_xlim(x_min, x_max)
ax_cov.set_ylabel("Coverage\n(read depth)", fontsize=10, fontweight="medium", color=INK)
ax_cov.set_ylim(0, coverage_df[VALUE].max() * 1.15)
ax_cov.set_xlabel("")
ax_cov.set_xticks([])
ax_cov.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax_cov.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
sns.despine(ax=ax_cov, bottom=True)

# -- Track 3: Variants — seaborn scatterplot with hue, style, and size encoding --
ax_var = axes[2]
ax_var.set_facecolor(PAGE_BG)
for pos, vtype, quality in zip(variant_df[START], variant_df[FEATURE_TYPE], variant_df[VALUE], strict=False):
    ax_var.plot([pos, pos], [0, quality], color=variant_colors[vtype], linewidth=1.2, alpha=0.6)
# size=VALUE encodes confidence as marker area — a distinctive seaborn feature
sns.scatterplot(
    data=variant_df,
    x=START,
    y=VALUE,
    hue=FEATURE_TYPE,
    style=FEATURE_TYPE,
    size=VALUE,
    sizes=(60, 200),
    markers=variant_markers,
    palette=variant_colors,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    zorder=3,
    ax=ax_var,
    legend=False,
)
variant_handles = [
    mlines.Line2D(
        [],
        [],
        color=variant_colors[t],
        marker=variant_markers[t],
        markersize=6,
        linewidth=0,
        markeredgecolor=PAGE_BG,
        label=t,
    )
    for t in variant_types
]
ax_var.legend(
    handles=variant_handles, fontsize=8, loc="upper right", framealpha=0.85, facecolor=ELEVATED_BG, edgecolor=INK_SOFT
)
ax_var.set_xlim(x_min, x_max)
ax_var.set_ylabel("Variants\n(quality)", fontsize=10, fontweight="medium", color=INK)
ax_var.set_ylim(0, variant_df[VALUE].max() * 1.21)
ax_var.set_xlabel("")
ax_var.set_xticks([])
ax_var.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax_var.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
sns.despine(ax=ax_var, bottom=True)

# -- Track 4: Regulatory elements --
ax_reg = axes[3]
ax_reg.set_facecolor(ELEVATED_BG)
ax_reg.set_ylim(-0.5, 1.5)
for reg_start, reg_end, reg_type in zip(reg_df[START], reg_df[END], reg_df[FEATURE_TYPE], strict=False):
    rect = mpatches.Rectangle(
        (reg_start, 0.15),
        reg_end - reg_start,
        0.7,
        facecolor=reg_colors[reg_type],
        edgecolor=PAGE_BG,
        linewidth=0.8,
        alpha=0.9,
    )
    ax_reg.add_patch(rect)
reg_handles = [mpatches.Patch(color=reg_colors[t], label=t) for t in reg_types]
ax_reg.legend(
    handles=reg_handles, fontsize=8, loc="upper right", framealpha=0.85, facecolor=ELEVATED_BG, edgecolor=INK_SOFT
)
ax_reg.set_xlim(x_min, x_max)
ax_reg.set_ylabel("Regulatory", fontsize=10, fontweight="medium", color=INK)
ax_reg.set_yticks([])
sns.despine(ax=ax_reg, left=True)

# Shared x-axis — shown on bottom track only
ax_reg.set_xlabel(f"Genomic Position ({chrom})", fontsize=10, color=INK)
ax_reg.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax_reg.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x / 1000:.0f}kb"))

# Save — bbox_inches must stay default (None) to preserve exact 3200×1800
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
