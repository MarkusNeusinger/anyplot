""" anyplot.ai
genome-track-multi: Genome Track Viewer
Library: altair 6.3.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-11-30
"""

import os
import sys


# Prevent self-shadowing: this file is named altair.py, same as the library.
# Python inserts the script's absolute directory into sys.path[0]; remove it
# so that `import altair` finds the installed package, not this file.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir and p not in ("", ".")]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
PAGE_BG_RGB = (0xFA, 0xF8, 0xF1) if THEME == "light" else (0x1A, 0x1A, 0x17)
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GENES, COVERAGE, VARIANTS, REGULATORY = "genes", "coverage", "variants", "regulatory"  # track names the plot draws
EXON, GENE_BODY = "exon", "gene"  # feature types of the gene track
FORWARD = "+"  # strand symbol of the forward strand

# Columns: set these to your table's column names
CHROM = "chromosome"  # role: chromosome
START = "start"  # role: start
END = "end"  # role: end
TRACK = "track"  # role: track
FEATURE = "feature_type"  # role: feature_type
VALUE = "value"  # role: value
STRAND = "strand"  # role: strand
LABEL = "label"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("features.csv")
np.random.seed(42)
exon_spans = [
    ("GENE-A", "+", 55_142_000, 55_143_200),
    ("GENE-A", "+", 55_144_500, 55_145_800),
    ("GENE-A", "+", 55_148_000, 55_149_500),
    ("GENE-A", "+", 55_152_000, 55_154_800),
    ("GENE-B", "-", 55_160_000, 55_161_500),
    ("GENE-B", "-", 55_163_000, 55_164_200),
    ("GENE-B", "-", 55_167_000, 55_168_800),
    ("GENE-B", "-", 55_171_000, 55_172_500),
    ("GENE-B", "-", 55_175_000, 55_177_800),
]
gene_spans = [("GENE-A", "+", 55_142_000, 55_155_000), ("GENE-B", "-", 55_160_000, 55_178_000)]
rows = [("chr7", s, e, "genes", "gene", np.nan, strand, name) for name, strand, s, e in gene_spans]
rows += [("chr7", s, e, "genes", "exon", np.nan, strand, name) for name, strand, s, e in exon_spans]

cov_start = np.arange(55_140_000, 55_190_000, 200)
depth = np.random.exponential(15, len(cov_start))
for _, _, exon_start, exon_end in exon_spans:
    inside = (cov_start >= exon_start) & (cov_start <= exon_end)
    depth[inside] += np.random.uniform(30, 60, inside.sum())
rows += [
    ("chr7", int(s), int(s) + 200, "coverage", "coverage", d, "", "") for s, d in zip(cov_start, depth, strict=True)
]

n_variants = 18
var_pos = np.sort(np.random.randint(55_141_000, 55_189_000, n_variants))
var_quality = np.random.uniform(20, 100, n_variants)
var_type = np.random.choice(["SNP", "Indel"], n_variants, p=[0.8, 0.2])
rows += [
    ("chr7", int(p), int(p), "variants", t, q, "", "") for p, q, t in zip(var_pos, var_quality, var_type, strict=True)
]

regulatory = [
    (55_140_500, 55_141_800, "Promoter"),
    (55_143_800, 55_144_400, "Enhancer"),
    (55_158_000, 55_159_500, "Promoter"),
    (55_169_500, 55_170_800, "Enhancer"),
    (55_180_000, 55_182_000, "Enhancer"),
]
rows += [("chr7", s, e, "regulatory", t, np.nan, "", "") for s, e, t in regulatory]

df = pd.DataFrame(rows, columns=[CHROM, START, END, TRACK, FEATURE, VALUE, STRAND, LABEL])

# Plot: reads only df and the constants above
ROW, ANGLE, MID = "row", "angle", "mid"
x_domain = [int(df[START].min()), int(df[END].max())]
x_scale = alt.Scale(domain=x_domain)
chrom_name = df[CHROM].iloc[0]
W = 700
GUTTER = 70  # fixed left extent so every track starts at the same x
no_axis = alt.Axis(labels=False, ticks=False, domain=False, title=None, grid=False)
def_axis_y = {"labels": False, "ticks": False, "domain": False, "grid": False, "minExtent": GUTTER}
gene_axis_y = alt.Axis(title="Genes", **def_axis_y)
regulatory_axis_y = alt.Axis(title="Regulatory", **def_axis_y)

genes = df[(df[TRACK] == GENES) & (df[FEATURE] == GENE_BODY)].copy()
genes[ROW] = np.arange(len(genes))[::-1]
exons = df[(df[TRACK] == GENES) & (df[FEATURE] == EXON)].copy()
exons[ROW] = exons[LABEL].map(dict(zip(genes[LABEL], genes[ROW], strict=True)))
row_scale = alt.Scale(domain=[-0.5, len(genes) - 0.5])

# Strand chevrons: five evenly spaced markers per gene, pointing along the strand
strand_rows = []
for _, gene in genes.iterrows():
    span = gene[END] - gene[START]
    for frac in np.linspace(0.08, 0.92, 5):
        strand_rows.append(
            {MID: gene[START] + frac * span, ROW: gene[ROW], ANGLE: 0 if gene[STRAND] == FORWARD else 180}
        )
strand_df = pd.DataFrame(strand_rows)

# Track 1: genes — intron lines + exon rectangles + strand chevrons + gene names
intron_lines = (
    alt.Chart(genes)
    .mark_rule(strokeWidth=2)
    .encode(
        x=alt.X(START, type="quantitative", scale=x_scale, axis=no_axis),
        x2=END,
        y=alt.Y(ROW, type="quantitative", scale=row_scale, axis=gene_axis_y),
        color=alt.value(IMPRINT_PALETTE[2]),
    )
)
exon_bars = (
    alt.Chart(exons)
    .mark_bar(height=22)
    .encode(
        x=alt.X(START, type="quantitative", scale=x_scale, axis=no_axis),
        x2=END,
        y=alt.Y(ROW, type="quantitative", scale=row_scale, axis=gene_axis_y),
        color=alt.value(IMPRINT_PALETTE[2]),
        tooltip=[alt.Tooltip(LABEL, type="nominal", title="Gene")],
    )
)
gene_labels = (
    alt.Chart(genes)
    .mark_text(fontSize=13, fontWeight="bold", align="left", dx=4, dy=-17)
    .encode(
        x=alt.X(START, type="quantitative", scale=x_scale, axis=no_axis),
        y=alt.Y(ROW, type="quantitative", scale=row_scale, axis=gene_axis_y),
        text=alt.Text(LABEL, type="nominal"),
        color=alt.value(INK),
    )
)
strand_marks = (
    alt.Chart(strand_df)
    .mark_point(shape="triangle-right", size=120, filled=True, opacity=0.75)
    .encode(
        x=alt.X(MID, type="quantitative", scale=x_scale, axis=no_axis),
        y=alt.Y(ROW, type="quantitative", scale=row_scale, axis=gene_axis_y),
        angle=alt.Angle(ANGLE, type="quantitative", scale=None),
        color=alt.value(IMPRINT_PALETTE[5]),
    )
)
gene_track = (intron_lines + exon_bars + gene_labels + strand_marks).properties(width=W, height=72)

# Track 2: coverage — elevated background + filled area from the zero baseline
coverage = df[df[TRACK] == COVERAGE]
COVERAGE_H = 92
track_bg = pd.DataFrame({START: [x_domain[0]], END: [x_domain[1]]})
coverage_bg = (
    alt.Chart(track_bg)
    .mark_rect(fill=ELEVATED_BG, opacity=1.0)
    .encode(
        x=alt.X(START, type="quantitative", scale=x_scale, axis=no_axis),
        x2=END,
        y=alt.value(0),
        y2=alt.value(COVERAGE_H),
    )
)
coverage_track = (
    coverage_bg
    + alt.Chart(coverage)
    .mark_area(interpolate="monotone", opacity=0.55, line={"color": IMPRINT_PALETTE[0], "strokeWidth": 1.5})
    .encode(
        x=alt.X(START, type="quantitative", scale=x_scale, axis=no_axis),
        y=alt.Y(
            VALUE,
            type="quantitative",
            title="Coverage (read depth)",
            axis=alt.Axis(tickCount=4, grid=False, minExtent=GUTTER),
        ),
        color=alt.value(IMPRINT_PALETTE[0]),
        tooltip=[
            alt.Tooltip(START, type="quantitative", title="Position", format=","),
            alt.Tooltip(VALUE, type="quantitative", title="Depth", format=".1f"),
        ],
    )
).properties(width=W, height=COVERAGE_H)

# Track 3: variants — lollipop sticks from the baseline plus quality-sized circles
variants = df[df[TRACK] == VARIANTS]
variant_types = list(dict.fromkeys(variants[FEATURE]))
variant_color = alt.Color(
    FEATURE,
    type="nominal",
    title="Variant",
    scale=alt.Scale(domain=variant_types, range=IMPRINT_PALETTE[: len(variant_types)]),
    legend=alt.Legend(
        orient="none",
        legendX=12,
        legendY=2,
        direction="horizontal",
        labelFontSize=11,
        titleFontSize=11,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        padding=4,
    ),
)
variant_x = alt.X(START, type="quantitative", scale=x_scale, axis=no_axis)
variant_y = alt.Y(
    VALUE, type="quantitative", title="Variants (quality)", scale=alt.Scale(domain=[0, variants[VALUE].max() * 1.1])
)
variant_sticks = (
    alt.Chart(variants)
    .mark_rule(strokeWidth=1.5, opacity=0.6)
    .encode(
        x=variant_x,
        y=variant_y.axis(tickCount=4, grid=False, minExtent=GUTTER),
        y2=alt.Y2(datum=0),
        color=variant_color,
    )
)
variant_dots = (
    alt.Chart(variants)
    .mark_circle(size=170, opacity=0.85)
    .encode(
        x=variant_x,
        y=variant_y.axis(tickCount=4, grid=False, minExtent=GUTTER),
        color=variant_color,
        tooltip=[
            alt.Tooltip(START, type="quantitative", title="Position", format=","),
            alt.Tooltip(VALUE, type="quantitative", title="Quality", format=".1f"),
            alt.Tooltip(FEATURE, type="nominal", title="Type"),
        ],
    )
)
variant_track = (variant_sticks + variant_dots).properties(width=W, height=84)

# Track 4: regulatory — elevated background + rectangles coloured by element type
regulatory_df = df[df[TRACK] == REGULATORY]
element_types = list(dict.fromkeys(regulatory_df[FEATURE]))
REGULATORY_H = 66
bottom_axis = alt.Axis(
    labelExpr="format(datum.value, ',.0f')", tickCount=6, grid=False, title=f"Genomic position ({chrom_name})"
)
regulatory_bg = (
    alt.Chart(track_bg)
    .mark_rect(fill=ELEVATED_BG, opacity=1.0)
    .encode(
        x=alt.X(START, type="quantitative", scale=x_scale, axis=bottom_axis),
        x2=END,
        y=alt.value(0),
        y2=alt.value(REGULATORY_H),
    )
)
regulatory_bars = (
    alt.Chart(regulatory_df)
    .mark_bar(height=44, cornerRadius=4)
    .encode(
        x=alt.X(START, type="quantitative", scale=x_scale, axis=bottom_axis),
        x2=END,
        y=alt.Y(datum=0, type="quantitative", scale=alt.Scale(domain=[-1, 1]), axis=regulatory_axis_y),
        color=alt.Color(
            FEATURE,
            type="nominal",
            title="Regulatory",
            scale=alt.Scale(domain=element_types, range=[IMPRINT_PALETTE[4], IMPRINT_PALETTE[3]][: len(element_types)]),
            legend=alt.Legend(
                orient="none",
                legendX=W * 0.64,
                legendY=2,
                direction="vertical",
                labelFontSize=11,
                titleFontSize=11,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                labelColor=INK_SOFT,
                titleColor=INK,
                padding=4,
            ),
        ),
        tooltip=[
            alt.Tooltip(FEATURE, type="nominal", title="Type"),
            alt.Tooltip(START, type="quantitative", title="Start", format=","),
            alt.Tooltip(END, type="quantitative", title="End", format=","),
        ],
    )
)
regulatory_track = (regulatory_bg + regulatory_bars).properties(width=W, height=REGULATORY_H)

# Combine tracks
chart = (
    alt.vconcat(gene_track, coverage_track, variant_track, regulatory_track, spacing=8)
    .resolve_scale(color="independent")
    .properties(
        background=PAGE_BG,
        padding=10,
        title=alt.Title("genome-track-multi · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(
        labelFontSize=12,
        titleFontSize=13,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
    )
    .configure_title(color=INK)
)

# Save: a vconcat cannot fit, so scale an overshoot down and centre on the 3200×1800 canvas
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG_RGB)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
