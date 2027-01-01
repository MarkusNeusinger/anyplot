"""anyplot.ai
genome-track-multi: Genome Track Viewer
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys

import numpy as np
import pandas as pd


# Work around naming conflict with plotnine.py script and plotnine package
_script_dir = os.path.dirname(os.path.abspath(__file__))
for _p in [_script_dir, "", "."]:
    if _p in sys.path:
        sys.path.remove(_p)

from plotnine import (  # noqa: E402
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_point,
    geom_rect,
    geom_ribbon,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme-adaptive chrome — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — 8 hues, hybrid-v3 sort
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Height of a track band by kind, in track units; tracks stack in table order, first on top
STRUCTURE, AREA, LOLLIPOP, BOX = "structure", "area", "lollipop", "box"  # track kinds
BAND_HEIGHT = {STRUCTURE: 1.0, AREA: 2.0, LOLLIPOP: 2.0, BOX: 1.0}
SHADED_KINDS = {AREA, BOX}  # kinds drawn on a subtly shaded band
REVERSE_STRAND = "-"  # chevrons point left on this strand, right otherwise
BAND_GAP = 0.5
QUALITY_SCALE = 100  # variant quality is drawn as a share of this value, from the track baseline
CHEVRON_STEP = 25  # strand chevrons along the gene body
CHEVRON_LENGTH = 400  # bp
CHEVRON_HEIGHT = 0.14  # track units
VALUE_CAPTION = {AREA: "read depth", LOLLIPOP: "quality"}  # what the height of a quantitative track stands for
CAPTION_DROP = 0.32  # track units between a track name and its caption
LABEL_GUTTER = 9000  # bp of margin left of the region that holds the track labels and value scales

# Columns: set these to your table's column names
CHROM = "chromosome"  # role: chromosome
START = "start"  # role: start
END = "end"  # role: end
TRACK = "track"  # role: track
FEATURE_TYPE = "feature_type"  # role: feature_type
VALUE = "value"  # role: value
STRAND = "strand"  # role: strand
LABEL = "label"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("features.csv")
# One row per feature: exons and the gene, coverage bins, variants and regulatory elements
np.random.seed(42)
region_start, region_end = 55_086_000, 55_141_000  # chr7, invented locus (~55 kb)

exon_start = [
    55_086_725,
    55_087_058,
    55_088_850,
    55_092_340,
    55_095_262,
    55_097_600,
    55_099_310,
    55_110_700,
    55_117_550,
    55_124_950,
    55_131_800,
    55_136_500,
    55_139_800,
]
exon_end = [
    55_087_020,
    55_087_350,
    55_089_150,
    55_092_580,
    55_095_530,
    55_097_870,
    55_099_550,
    55_110_960,
    55_117_810,
    55_125_200,
    55_132_050,
    55_136_750,
    55_140_100,
]
gene_rows = pd.DataFrame(
    {
        START: [min(exon_start)] + exon_start,
        END: [max(exon_end)] + exon_end,
        FEATURE_TYPE: ["gene"] + ["exon"] * len(exon_start),
        LABEL: ["TKRV1"] + [None] * len(exon_start),
    }
)
gene_rows[TRACK] = "genes"
gene_rows[STRAND] = "+"
gene_rows[VALUE] = np.nan

# Coverage: baseline wave, boosted around each exon, plus noise
bin_start = np.arange(region_start, region_end, 150)
depth = 25 + 12 * np.sin(np.linspace(0, 3.5 * np.pi, len(bin_start)))
for s, e in zip(exon_start, exon_end, strict=True):
    near_exon = (bin_start >= s - 800) & (bin_start <= e + 800)
    depth[near_exon] += np.random.uniform(15, 45)
depth += np.random.normal(0, 4, len(bin_start))
coverage_rows = pd.DataFrame(
    {START: bin_start, END: np.minimum(bin_start + 150, region_end), VALUE: np.maximum(depth, 0)}
)
coverage_rows[TRACK] = "coverage"
coverage_rows[FEATURE_TYPE] = "bin"

# Variants: SNPs and indels with a quality score
n_variants = 18
variant_pos = np.sort(np.random.randint(region_start + 500, region_end - 500, n_variants))
variant_quality = np.random.uniform(10, 100, n_variants)
variant_rows = pd.DataFrame(
    {
        START: variant_pos,
        END: variant_pos,
        VALUE: variant_quality,
        FEATURE_TYPE: np.random.choice(["SNP", "Indel"], n_variants, p=[0.75, 0.25]),
    }
)
variant_rows[TRACK] = "variants"

# Regulatory elements
regulatory_rows = pd.DataFrame(
    {
        START: [55_086_200, 55_088_400, 55_093_100, 55_098_900, 55_112_300, 55_120_000, 55_128_500, 55_135_200],
        END: [55_086_700, 55_088_800, 55_093_500, 55_099_250, 55_112_700, 55_120_450, 55_128_900, 55_135_600],
        FEATURE_TYPE: ["Promoter", "Enhancer", "Enhancer", "Enhancer", "Enhancer", "Insulator", "Enhancer", "Enhancer"],
    }
)
regulatory_rows[TRACK] = "regulatory"

df = pd.concat([gene_rows, coverage_rows, variant_rows, regulatory_rows], ignore_index=True)
df[CHROM] = "chr7"
df = df[[CHROM, START, END, TRACK, FEATURE_TYPE, VALUE, STRAND, LABEL]]

# Plot: reads only df and the constants above
region_lo, region_hi = df[START].min(), df[END].max()
names = df[TRACK].unique().tolist()

# Kind of each track, read from its rows: a strand marks a gene track, values on zero-width rows
# are lollipops, values on spans are an area, and rows without values are boxes
kinds = {}
for name in names:
    sub = df[df[TRACK] == name]
    if sub[STRAND].notna().any():
        kinds[name] = STRUCTURE
    elif sub[VALUE].notna().any():
        kinds[name] = LOLLIPOP if (sub[START] == sub[END]).all() else AREA
    else:
        kinds[name] = BOX

# Stack the bands from the bottom: the last track sits lowest
bands = {}
cursor = 0.0
for name in reversed(names):
    bands[name] = (cursor, cursor + BAND_HEIGHT[kinds[name]])
    cursor = bands[name][1] + BAND_GAP
y_lo, y_hi = -0.2, cursor - BAND_GAP + 0.3

x_lo = region_lo - LABEL_GUTTER
shaded = pd.DataFrame(
    [(x_lo, region_hi, *bands[n]) for n in names if kinds[n] in SHADED_KINDS], columns=["xmin", "xmax", "ymin", "ymax"]
)
separators = pd.DataFrame({"yintercept": [bands[n][0] - BAND_GAP / 2 for n in names[:-1]]})
track_labels = pd.DataFrame(
    {"x": x_lo + 600, "y": [sum(bands[n]) / 2 for n in names], "text": [str(n).title() for n in names]}
)

# Value scale of each quantitative track: zero at the band baseline, the top value at the band top
scale_rows = []
for name in names:
    sub = df[df[TRACK] == name]
    top = sub[VALUE].max() if kinds[name] == AREA else QUALITY_SCALE
    if kinds[name] in (AREA, LOLLIPOP):
        scale_rows += [(bands[name][0], "0"), (bands[name][1], f"{top:.0f}")]
value_scales = pd.DataFrame(scale_rows, columns=["y", "text"])
value_scales["x"] = region_lo - 350
value_captions = pd.DataFrame(
    {
        "x": x_lo + 600,
        "y": [sum(bands[n]) / 2 - CAPTION_DROP for n in names if kinds[n] in VALUE_CAPTION],
        "text": [VALUE_CAPTION[kinds[n]] for n in names if kinds[n] in VALUE_CAPTION],
    }
)
axis_rule = pd.DataFrame(
    [(region_lo, region_lo, *bands[n]) for n in names if kinds[n] in (AREA, LOLLIPOP)],
    columns=["x", "xend", "y", "yend"],
)

layers = []
variant_palette, regulatory_palette = {}, {}
variant_title, regulatory_title = "", ""
for name in names:
    sub = df[df[TRACK] == name]
    lo, hi = bands[name]
    centre, half = (lo + hi) / 2, (hi - lo) / 4

    if kinds[name] == STRUCTURE:
        # Exon rectangles joined by intron lines, strand chevrons and the gene label
        exons = sub[sub[LABEL].isna()].sort_values(START).assign(ymin=centre - half, ymax=centre + half)
        gene = sub[sub[LABEL].notna()].iloc[0]
        introns = pd.DataFrame(
            {
                "x": exons[END].iloc[:-1].to_numpy(),
                "xend": exons[START].iloc[1:].to_numpy(),
                "y": centre,
                "yend": centre,
            }
        )
        direction = -1 if gene[STRAND] == REVERSE_STRAND else 1
        chevron_x = np.linspace(region_lo + 3000, region_hi - 3000, CHEVRON_STEP)
        chevrons = pd.concat(
            [
                pd.DataFrame(
                    {"x": chevron_x + direction * CHEVRON_LENGTH, "xend": chevron_x, "y": centre, "yend": centre + dy}
                )
                for dy in (CHEVRON_HEIGHT, -CHEVRON_HEIGHT)
            ]
        )
        gene_label = pd.DataFrame(
            {"x": [(gene[START] + gene[END]) / 2], "y": [centre + 0.42], "text": [f"{gene[LABEL]}  ({gene[STRAND]})"]}
        )
        layers += [
            geom_segment(data=introns, mapping=aes(x="x", xend="xend", y="y", yend="yend"), color=INK_SOFT, size=0.6),
            geom_segment(
                data=chevrons,
                mapping=aes(x="x", xend="xend", y="y", yend="yend"),
                color=INK_SOFT,
                size=0.55,
                alpha=0.85,
            ),
            geom_rect(
                data=exons,
                mapping=aes(xmin=START, xmax=END, ymin="ymin", ymax="ymax"),
                fill=IMPRINT_PALETTE[2],
                color=PAGE_BG,
                size=0.25,
            ),
            geom_text(
                data=gene_label,
                mapping=aes(x="x", y="y", label="text"),
                size=8,
                color=INK,
                fontstyle="italic",
                fontweight="bold",
            ),
        ]

    elif kinds[name] == AREA:
        # Filled area of read depth rising from the track baseline
        area = pd.DataFrame(
            {"x": sub[START].to_numpy(), "ymin": lo, "ymax": lo + sub[VALUE].to_numpy() / sub[VALUE].max() * (hi - lo)}
        )
        layers.append(
            geom_ribbon(
                data=area,
                mapping=aes(x="x", ymin="ymin", ymax="ymax"),
                fill=IMPRINT_PALETTE[5],
                alpha=0.65,
                color=IMPRINT_PALETTE[5],
                size=0.2,
            )
        )

    elif kinds[name] == LOLLIPOP:
        # Lollipops: stem height is the quality share, measured from the track baseline
        types = sub[FEATURE_TYPE].value_counts().index.tolist()
        variant_palette = {t: IMPRINT_PALETTE[i] for i, t in enumerate(types)}
        variant_title = "Variant Type"
        stems = pd.DataFrame(
            {"x": sub[START].to_numpy(), "y": lo, "yend": lo + sub[VALUE].to_numpy() / QUALITY_SCALE * (hi - lo)}
        )
        heads = pd.DataFrame(
            {
                "x": stems["x"],
                "y": stems["yend"],
                "variant_type": pd.Categorical(sub[FEATURE_TYPE].to_numpy(), categories=types, ordered=True),
            }
        )
        layers += [
            geom_segment(data=stems, mapping=aes(x="x", xend="x", y="y", yend="yend"), color=INK_MUTED, size=0.5),
            geom_point(data=heads, mapping=aes(x="x", y="y", color="variant_type"), size=3, alpha=0.9),
        ]

    else:
        # Colored rectangles spanning each element
        types = sub[FEATURE_TYPE].unique().tolist()
        regulatory_palette = {t: IMPRINT_PALETTE[2 + i] for i, t in enumerate(types)}
        regulatory_title = str(name).title()
        boxes = pd.DataFrame(
            {
                "xmin": sub[START].to_numpy(),
                "xmax": sub[END].to_numpy(),
                "ymin": centre - half,
                "ymax": centre + half,
                "element": pd.Categorical(sub[FEATURE_TYPE].to_numpy(), categories=types, ordered=True),
            }
        )
        layers.append(
            geom_rect(data=boxes, mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="element"))
        )

plot = (
    ggplot()
    + geom_rect(
        data=shaded, mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"), fill=ELEVATED_BG, alpha=0.8
    )
    + geom_hline(data=separators, mapping=aes(yintercept="yintercept"), color=INK_MUTED, size=0.4, linetype="dashed")
)
for layer in layers:
    plot += layer
plot = (
    plot
    + scale_color_manual(name=variant_title, values=variant_palette, guide=guide_legend(order=1))
    + scale_fill_manual(name=regulatory_title, values=regulatory_palette, guide=guide_legend(order=2))
    + geom_segment(data=axis_rule, mapping=aes(x="x", xend="xend", y="y", yend="yend"), color=INK_SOFT, size=0.4)
    + geom_text(data=value_scales, mapping=aes(x="x", y="y", label="text"), size=7, ha="right", color=INK_SOFT)
    + geom_text(data=value_captions, mapping=aes(x="x", y="y", label="text"), size=8, ha="left", color=INK_SOFT)
    + geom_text(
        data=track_labels, mapping=aes(x="x", y="y", label="text"), size=8, ha="left", fontweight="bold", color=INK_SOFT
    )
    + scale_x_continuous(
        breaks=np.arange(np.ceil(region_lo / 10_000) * 10_000, region_hi + 1, 10_000),
        labels=lambda x: [f"{int(v):,}" for v in x],
        limits=(x_lo, region_hi),
        expand=(0.01, 0),
    )
    + scale_y_continuous(limits=(y_lo, y_hi), breaks=[], expand=(0, 0))
    + labs(
        title="genome-track-multi · python · plotnine · anyplot.ai", x=f"Genomic Position ({df[CHROM].iloc[0]})", y=""
    )
    # Theme-adaptive chrome (Imprint palette canonical tokens)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK),
        axis_title_x=element_text(size=10, color=INK),
        axis_title_y=element_blank(),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_blank(),
        axis_ticks_major_y=element_blank(),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key_size=10,
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_y=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=None),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
    + guides(fill=guide_legend(override_aes={"alpha": 1}))
)

# Save — landscape 3200×1800 px (8 in × 4.5 in @ 400 dpi)
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
