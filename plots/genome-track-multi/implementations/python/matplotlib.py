""" anyplot.ai
genome-track-multi: Genome Track Viewer
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-01
"""

import os

import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (all eight positions, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
GENE_COLOR = IMPRINT_PALETTE[0]  # gene exons (first categorical series)
COVERAGE_COLOR = IMPRINT_PALETTE[2]  # read depth (blue: semantic fit for sequencing flow)

# Constants
TRACK_NAMES = {"coverage": "Coverage\n(depth)", "variants": "Variants\n(quality)"}
VARIANT_COLORS = [IMPRINT_PALETTE[1], IMPRINT_PALETTE[3]] + IMPRINT_PALETTE[4:]  # SNP lavender, indel ochre, then rest
VARIANT_MARKERS = ["o", "D", "s", "^", "v", "P"]  # shape repeats the color encoding for color-vision safety
REGULATORY_COLORS = IMPRINT_PALETTE[4:]  # promoter red, enhancer cyan, insulator rose, then rest
STRUCTURE, DEPTH, LOLLIPOP, INTERVAL = "structure", "depth", "lollipop", "interval"  # track kinds
FORWARD = "+"  # forward-strand marker
HEIGHT_RATIOS = {STRUCTURE: 2, DEPTH: 2.5, LOLLIPOP: 1.5, INTERVAL: 1.9}

# Columns: set these to your table's column names
CHROMOSOME = "chromosome"  # role: chromosome
START = "start"  # role: start
END = "end"  # role: end
TRACK = "track"  # role: track
FEATURE_TYPE = "feature_type"  # role: feature_type
VALUE = "value"  # role: value
STRAND = "strand"  # role: strand
LABEL = "label"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("features.csv")
# Example: chr7 region with four invented genes, one row per feature
np.random.seed(42)
region_start, region_end = 27_200_000, 27_280_000
genes = [
    (
        "NVLK1",
        "+",
        27_204_000,
        27_214_000,
        [(27_204_000, 27_205_500), (27_207_000, 27_208_200), (27_211_000, 27_214_000)],
    ),
    (
        "RSPD4",
        "+",
        27_220_000,
        27_232_000,
        [(27_220_000, 27_221_800), (27_225_000, 27_226_500), (27_229_500, 27_232_000)],
    ),
    (
        "TMQB2",
        "-",
        27_240_000,
        27_258_000,
        [(27_240_000, 27_242_500), (27_247_000, 27_249_000), (27_254_000, 27_258_000)],
    ),
    (
        "KLRV3",
        "+",
        27_262_000,
        27_275_000,
        [(27_262_000, 27_264_000), (27_268_000, 27_270_500), (27_273_000, 27_275_000)],
    ),
]
rows = []
for name, strand, _g_start, _g_end, exons in genes:
    rows += [("chr7", e_s, e_e, "genes", "exon", np.nan, strand, name) for e_s, e_e in exons]

# Coverage: simulated RNA-seq read depth, enriched inside exons
cov_pos = np.linspace(region_start, region_end, 800)
cov_base = np.random.exponential(5, 800)
for _, _, _, _, exons in genes:
    for e_s, e_e in exons:
        mask = (cov_pos >= e_s) & (cov_pos <= e_e)
        cov_base[mask] += np.random.exponential(40, mask.sum())
cov_depth = np.convolve(cov_base, np.ones(5) / 5, mode="same")
rows += [("chr7", int(p), int(p), "coverage", "read_depth", d, "", "") for p, d in zip(cov_pos, cov_depth, strict=True)]

# Variants: SNPs and indels with Phred-like quality scores
var_pos = [27_205_200, 27_208_100, 27_215_000, 27_221_500, 27_226_200, 27_233_000, 27_241_800, 27_248_500]
var_pos += [27_255_500, 27_263_500, 27_269_000, 27_274_200, 27_237_000, 27_260_000, 27_270_800]
var_type = ["SNP"] * 10 + ["indel"] * 5
var_qual = np.random.uniform(20, 100, len(var_pos))
rows += [("chr7", p, p, "variants", t, q, "", "") for p, t, q in zip(var_pos, var_type, var_qual, strict=True)]

# Regulatory elements
regulatory = [
    ("Promoter", 27_202_000, 27_204_000),
    ("Enhancer", 27_216_000, 27_219_000),
    ("Promoter", 27_218_500, 27_220_000),
    ("Enhancer", 27_234_000, 27_238_000),
    ("Insulator", 27_238_500, 27_240_000),
    ("Promoter", 27_258_000, 27_259_500),
    ("Promoter", 27_260_500, 27_262_000),
    ("Enhancer", 27_276_000, 27_279_000),
]
rows += [("chr7", s, e, "regulatory", t, np.nan, "", "") for t, s, e in regulatory]

df = pd.DataFrame(rows, columns=[CHROMOSOME, START, END, TRACK, FEATURE_TYPE, VALUE, STRAND, LABEL])

# Plot: reads only df and the constants above
chrom = df[CHROMOSOME].iloc[0]
x_min, x_max = df[START].min(), df[END].max()
title = "genome-track-multi · python · matplotlib · anyplot.ai"

# Classify each track by the shape of its rows: strand -> gene structure, no value -> intervals,
# value -> read depth (the track with most rows) or lollipops (the other value tracks)
tracks = [(name, rows) for name, rows in df.groupby(TRACK, sort=False)]
value_sizes = [len(rows) for _, rows in tracks if rows[VALUE].notna().any()]
kinds = []
for _, rows in tracks:
    if rows[STRAND].fillna("").astype(str).str.strip().ne("").any():
        kinds.append(STRUCTURE)
    elif not rows[VALUE].notna().any():
        kinds.append(INTERVAL)
    else:
        kinds.append(DEPTH if len(rows) == max(value_sizes) else LOLLIPOP)
exon_rows = pd.concat([rows for (_, rows), kind in zip(tracks, kinds, strict=True) if kind == STRUCTURE])

fig, axes = plt.subplots(
    len(tracks),
    1,
    figsize=(8, 4.5),
    dpi=400,
    sharex=True,
    facecolor=PAGE_BG,
    gridspec_kw={"height_ratios": [HEIGHT_RATIOS[kind] for kind in kinds]},
    squeeze=False,
)
axes = axes[:, 0]
fig.subplots_adjust(left=0.115, right=0.97, top=0.90, bottom=0.14, hspace=0.12)

# Subtle exon guide bands across all tracks connect peaks, variants and elements to the gene exons
for ax in axes:
    ax.set_facecolor(PAGE_BG)
    ax.broken_barh(
        list(zip(exon_rows[START], exon_rows[END] - exon_rows[START], strict=True)),
        (0, 1),
        transform=ax.get_xaxis_transform(),
        alpha=0.05,
        color=GENE_COLOR,
        zorder=0,
    )

for ax, (track_name, rows), kind in zip(axes, tracks, kinds, strict=True):
    ax.set_ylabel(
        TRACK_NAMES.get(track_name, str(track_name).capitalize()),
        fontsize=10,
        fontweight="medium",
        labelpad=6,
        color=INK,
    )
    ax.tick_params(axis="x", which="both", bottom=False)

    if kind == STRUCTURE:
        # Exons as rectangles, introns as thin lines spanning each gene, chevrons for strand direction
        yc = 0.5
        for name, exons in rows.groupby(LABEL, sort=False):
            g_start, g_end, strand = exons[START].min(), exons[END].max(), exons[STRAND].iloc[0]
            ax.plot([g_start, g_end], [yc, yc], color=GENE_COLOR, linewidth=1.5, solid_capstyle="butt", alpha=0.45)
            n_chevrons = max(2, int((g_end - g_start) / 3000))
            dx = 600 if strand == FORWARD else -600
            chevrons = [
                [(cx - dx, yc - 0.12), (cx, yc), (cx - dx, yc + 0.12)]
                for cx in np.linspace(g_start + 1500, g_end - 1500, n_chevrons)
            ]
            ax.add_collection(LineCollection(chevrons, colors=GENE_COLOR, linewidths=1.0, alpha=0.55))
            for exon_s, exon_e in zip(exons[START], exons[END], strict=True):
                ax.add_patch(
                    mpatches.Rectangle(
                        (exon_s, yc - 0.28),
                        exon_e - exon_s,
                        0.56,
                        facecolor=GENE_COLOR,
                        edgecolor=PAGE_BG,
                        linewidth=0.8,
                    )
                )
            txt = ax.text(
                (g_start + g_end) / 2,
                yc + 0.48,
                f"{name} {'▶' if strand == '+' else '◀'}",
                fontsize=8,
                va="bottom",
                ha="center",
                color=INK,
                fontweight="semibold",
            )
            txt.set_path_effects([pe.withStroke(linewidth=2, foreground=PAGE_BG)])
        ax.set_ylim(yc - 0.65, yc + 0.85)
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)

    elif kind == DEPTH:
        # Filled area of read depth rising from the track's zero baseline
        ax.set_axisbelow(True)
        ax.yaxis.grid(True, alpha=0.12, linewidth=0.6, color=INK)
        ax.fill_between(rows[START], rows[VALUE], alpha=0.28, color=COVERAGE_COLOR, linewidth=0)
        ax.plot(rows[START], rows[VALUE], color=COVERAGE_COLOR, linewidth=1.2, alpha=0.85)
        ax.set_ylim(0, rows[VALUE].max() * 1.15)

    elif kind == LOLLIPOP:
        # Lollipops: stem height is the quality score measured from the track baseline
        ax.set_axisbelow(True)
        ax.yaxis.grid(True, alpha=0.12, linewidth=0.6, color=INK)
        variant_types = list(rows[FEATURE_TYPE].unique())
        stem_colors = [VARIANT_COLORS[variant_types.index(t)] for t in rows[FEATURE_TYPE]]
        stems = [[(p, 0), (p, q / 100)] for p, q in zip(rows[START], rows[VALUE], strict=True)]
        ax.add_collection(LineCollection(stems, colors=stem_colors, linewidths=1.5, alpha=0.55))
        for i, vtype in enumerate(variant_types):
            group = rows[rows[FEATURE_TYPE] == vtype]
            ax.scatter(
                group[START],
                group[VALUE] / 100,
                color=VARIANT_COLORS[i],
                marker=VARIANT_MARKERS[i],
                s=55 if i == 0 else 45,
                edgecolors=PAGE_BG,
                linewidth=0.6,
                zorder=3,
                label=str(vtype)[0].upper() + str(vtype)[1:],
            )
        leg = ax.legend(
            fontsize=8,
            loc="upper center",
            ncol=len(variant_types),
            framealpha=0.9,
            edgecolor=INK_SOFT,
            handletextpad=0.4,
            borderpad=0.4,
        )
        leg.get_frame().set_facecolor(ELEVATED_BG)
        plt.setp(leg.get_texts(), color=INK_SOFT)
        ax.set_ylim(0, max(1.0, rows[VALUE].max() / 100) * 1.6)
        ax.set_yticks([0, 0.5, 1.0])
        ax.set_yticklabels(["0", "50", "100"])

    else:
        # Regulatory elements as rectangles coloured by element type
        element_types = list(rows[FEATURE_TYPE].unique())
        for r_type, r_start, r_end in zip(rows[FEATURE_TYPE], rows[START], rows[END], strict=True):
            color = REGULATORY_COLORS[element_types.index(r_type)]
            ax.add_patch(
                mpatches.Rectangle(
                    (r_start, 0.15), r_end - r_start, 0.7, facecolor=color, edgecolor=PAGE_BG, linewidth=0.8, alpha=0.88
                )
            )
            if r_end - r_start > 0.025 * (x_max - x_min):
                ax.text(
                    (r_start + r_end) / 2,
                    0.5,
                    str(r_type)[0],
                    fontsize=8,
                    ha="center",
                    va="center",
                    # ink on light fills (cyan), white on dark fills (red, rose): at least 3:1 either way
                    color="#1A1A17" if np.dot(to_rgb(color), (0.2126, 0.7152, 0.0722)) > 0.5 else "white",
                    fontweight="bold",
                )
        patches = [mpatches.Patch(color=REGULATORY_COLORS[i], label=t) for i, t in enumerate(element_types)]
        leg = ax.legend(
            handles=patches, fontsize=8, loc="upper right", framealpha=0.9, edgecolor=INK_SOFT, ncol=len(patches)
        )
        leg.get_frame().set_facecolor(ELEVATED_BG)
        plt.setp(leg.get_texts(), color=INK_SOFT)
        ax.set_ylim(0, 1.7)
        ax.set_yticks([])

    if kind in (DEPTH, LOLLIPOP):
        ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
        for side in ("top", "right", "bottom"):
            ax.spines[side].set_visible(False)
        ax.spines["left"].set_color(INK_SOFT)
    elif kind == INTERVAL:
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(INK_SOFT)

# Shared x-axis (labelled on the bottom track only)
ax_bottom = axes[-1]
ax_bottom.set_xlim(x_min, x_max)
ax_bottom.set_xlabel(f"Genomic Position — {chrom} (Mb)", fontsize=10, color=INK)
ax_bottom.tick_params(axis="x", which="both", bottom=True, labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax_bottom.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x / 1e6:.2f}"))

fig.suptitle(title, fontsize=12, fontweight="medium", color=INK, y=0.97)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
