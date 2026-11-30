""" anyplot.ai
genome-track-multi: Genome Track Viewer
Library: plotly 7.1.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Theme tokens — Imprint palette + theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
TRACK_BG = "rgba(26,26,23,0.04)" if THEME == "light" else "rgba(240,239,232,0.04)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
EXON_COLOR = IMPRINT_PALETTE[0]  # brand green (gene annotation)
COVERAGE_COLOR = IMPRINT_PALETTE[2]  # blue (expression depth)
INTRON_COLOR = INK_SOFT  # theme-adaptive structural chrome

# Constants
STRAND_SIGN = {"+": 1, "-": -1}  # arrow direction along the genomic axis
# Semantic styles per feature type; unknown types fall back to the palette
VARIANT_STYLE = {
    "SNP": (IMPRINT_PALETTE[3], "circle", 10),  # ochre
    "Indel": (IMPRINT_PALETTE[4], "diamond", 12),  # matte red, more impactful
}
REGULATORY_COLOR = {
    "Promoter": IMPRINT_PALETTE[1],  # lavender
    "Enhancer": IMPRINT_PALETTE[5],  # cyan
    "CTCF": IMPRINT_PALETTE[7],  # lime
}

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
np.random.seed(42)

# Genomic region: chr7, EGFR locus
region_start = 55_086_000
region_end = 55_280_000

# Gene track — EGFR structure (28 exons)
exons = [
    (55_086_714, 55_087_058),
    (55_152_580, 55_152_770),
    (55_154_000, 55_154_200),
    (55_155_830, 55_156_100),
    (55_160_100, 55_160_450),
    (55_165_300, 55_165_600),
    (55_168_500, 55_168_800),
    (55_174_700, 55_175_100),
    (55_181_300, 55_181_600),
    (55_191_700, 55_192_100),
    (55_198_700, 55_199_200),
    (55_200_700, 55_201_100),
    (55_209_900, 55_210_300),
    (55_211_000, 55_211_400),
    (55_218_900, 55_219_200),
    (55_220_200, 55_220_600),
    (55_223_500, 55_224_000),
    (55_227_900, 55_228_500),
    (55_229_200, 55_229_600),
    (55_231_400, 55_231_800),
    (55_233_800, 55_234_300),
    (55_236_300, 55_236_700),
    (55_238_800, 55_239_200),
    (55_240_500, 55_241_000),
    (55_249_000, 55_249_400),
    (55_259_400, 55_259_800),
    (55_266_400, 55_266_800),
    (55_268_800, 55_270_500),
]
genes = pd.DataFrame(
    {
        CHROM: "chr7",
        START: [e[0] for e in exons],
        END: [e[1] for e in exons],
        TRACK: "genes",
        FEATURE: "exon",
        VALUE: np.nan,
        STRAND: "+",
        LABEL: "EGFR",
    }
)

# Coverage track — RNA-seq read depth, clipped at the 95th percentile
# so the extreme 3' spike does not compress the smaller exon peaks
positions = np.linspace(region_start, region_end, 2000)
base_coverage = np.random.exponential(5, 2000)
for ex_start, ex_end in exons:
    mask = (positions >= ex_start) & (positions <= ex_end)
    base_coverage[mask] += np.random.exponential(40, mask.sum())
coverage = np.convolve(base_coverage, np.ones(15) / 15, mode="same")
coverage = np.clip(coverage, 0, np.percentile(coverage, 95))
coverage_rows = pd.DataFrame(
    {
        CHROM: "chr7",
        START: positions,
        END: positions,
        TRACK: "coverage",
        FEATURE: "read depth",
        VALUE: coverage,
        STRAND: np.nan,
        LABEL: np.nan,
    }
)

# Variant track — SNPs and indels with Phred-scale quality scores
variant_positions = [
    55_092_000,
    55_155_900,
    55_160_250,
    55_174_800,
    55_191_800,
    55_199_100,
    55_210_200,
    55_220_400,
    55_228_200,
    55_240_700,
    55_249_200,
    55_259_600,
    55_269_000,
]
variant_rows = pd.DataFrame(
    {
        CHROM: "chr7",
        START: variant_positions,
        END: variant_positions,
        TRACK: "variants",
        FEATURE: ["SNP", "SNP", "Indel", "SNP", "SNP", "SNP", "Indel", "SNP", "SNP", "SNP", "SNP", "Indel", "SNP"],
        VALUE: np.random.uniform(20, 99, len(variant_positions)),
        STRAND: np.nan,
        LABEL: [
            "rs121434568",
            "rs28929495",
            "ins_3bp",
            "rs121913229",
            "rs1050171",
            "rs2227983",
            "del_2bp",
            "rs121434569",
            "rs56289927",
            "rs17290699",
            "rs10241451",
            "ins_5bp",
            "rs11543848",
        ],
    }
)

# Regulatory track — promoters, enhancers, CTCF binding sites
reg_elements = [
    (55_084_500, 55_086_700, "Promoter"),
    (55_100_000, 55_103_000, "Enhancer"),
    (55_130_000, 55_133_000, "CTCF"),
    (55_148_000, 55_151_000, "Enhancer"),
    (55_170_000, 55_172_500, "Enhancer"),
    (55_205_000, 55_208_000, "CTCF"),
    (55_245_000, 55_248_000, "Enhancer"),
    (55_272_000, 55_275_000, "Promoter"),
]
regulatory_rows = pd.DataFrame(
    {
        CHROM: "chr7",
        START: [r[0] for r in reg_elements],
        END: [r[1] for r in reg_elements],
        TRACK: "regulatory",
        FEATURE: [r[2] for r in reg_elements],
        VALUE: np.nan,
        STRAND: np.nan,
        LABEL: np.nan,
    }
)

df = pd.concat([genes, coverage_rows, variant_rows, regulatory_rows], ignore_index=True)

# Plot — one subplot row per track, sharing the genomic x-axis
tracks = list(df[TRACK].unique())
empty = df.iloc[0:0]
parts = [df[df[TRACK] == t] for t in tracks[:4]]
gene_rows, cov_rows, var_rows, reg_rows = parts + [empty] * (4 - len(parts))
tracks = tracks[:4] + [""] * (4 - len(tracks))
chrom = df[CHROM].iloc[0]
view_start, view_end = df[START].min(), df[END].max()
gene_start = gene_rows[START].min() if len(gene_rows) else view_start
gene_end = gene_rows[END].max() if len(gene_rows) else view_end
gene_name = gene_rows[LABEL].iloc[0] if len(gene_rows) else ""
gene_strand = gene_rows[STRAND].iloc[0] if len(gene_rows) else ""
view_pad = 0.02 * (view_end - view_start)

fig = make_subplots(
    rows=len(tracks), cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.2, 0.35, 0.2, 0.2]
)

# Track 1: Gene annotations — intron line, exon rectangles, strand arrows
gene_y = 0.5
fig.add_trace(
    go.Scatter(
        x=[gene_start, gene_end],
        y=[gene_y, gene_y],
        mode="lines",
        line={"color": INTRON_COLOR, "width": 2},
        showlegend=False,
        hoverinfo="skip",
    ),
    row=1,
    col=1,
)
for ex_start, ex_end in zip(gene_rows[START], gene_rows[END], strict=True):
    fig.add_shape(
        type="rect",
        x0=ex_start,
        x1=ex_end,
        y0=0.2,
        y1=0.8,
        fillcolor=EXON_COLOR,
        line={"color": EXON_COLOR, "width": 1},
        row=1,
        col=1,
    )
arrow_dx = 0.01 * (view_end - view_start)
for pos in np.linspace(gene_start + 5000, gene_end - 5000, 12):
    in_exon = ((gene_rows[START] <= pos) & (pos <= gene_rows[END])).any()
    if not in_exon:
        fig.add_annotation(
            x=pos,
            y=gene_y,
            ax=pos - STRAND_SIGN.get(gene_strand, 1) * arrow_dx,
            ay=gene_y,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=2,
            arrowsize=1.5,
            arrowwidth=1.5,
            arrowcolor=INTRON_COLOR,
            row=1,
            col=1,
        )
fig.add_annotation(
    x=(gene_start + gene_end) / 2,
    y=1.1,
    text=f"<b>{gene_name}</b> ({gene_strand})",
    showarrow=False,
    font={"size": 12, "color": EXON_COLOR},
    xref="x",
    yref="y",
    row=1,
    col=1,
)

# Track 2: Coverage (filled area from the track's zero baseline)
cov_fill = "rgba(68,103,163,0.35)" if THEME == "light" else "rgba(68,103,163,0.5)"
fig.add_trace(
    go.Scatter(
        x=cov_rows[START],
        y=cov_rows[VALUE],
        mode="lines",
        fill="tozeroy",
        fillcolor=cov_fill,
        line={"color": COVERAGE_COLOR, "width": 1.5},
        showlegend=False,
        hovertemplate="Position: %{x:,.0f}<br>Coverage: %{y:.1f}x<extra></extra>",
    ),
    row=2,
    col=1,
)

# Track 3: Variant lollipops — one stem trace and one head trace per variant type
for i, (vtype, rows) in enumerate(var_rows.groupby(FEATURE, sort=False)):
    color, symbol, size = VARIANT_STYLE.get(vtype, (IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], "circle", 10))
    stem_x = [v for p in rows[START] for v in (p, p, None)]
    stem_y = [v for q in rows[VALUE] for v in (0, q, None)]
    fig.add_trace(
        go.Scatter(
            x=stem_x, y=stem_y, mode="lines", line={"color": color, "width": 2}, showlegend=False, hoverinfo="skip"
        ),
        row=3,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=rows[START],
            y=rows[VALUE],
            mode="markers",
            name=str(vtype),
            text=rows[LABEL],
            marker={"size": size, "color": color, "symbol": symbol, "line": {"color": PAGE_BG, "width": 1.5}},
            hovertemplate="%{text}<br>Type: " + str(vtype) + "<br>Position: %{x:,}<br>Quality: %{y:.1f}<extra></extra>",
        ),
        row=3,
        col=1,
    )

# Track 4: Regulatory elements (rectangles; invisible marker traces name each type in the legend)
seen_types = set()
for i, (reg_start, reg_end, reg_type) in enumerate(zip(reg_rows[START], reg_rows[END], reg_rows[FEATURE], strict=True)):
    color = REGULATORY_COLOR.get(reg_type, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)])
    fig.add_shape(
        type="rect",
        x0=reg_start,
        y0=0.1,
        x1=reg_end,
        y1=0.9,
        fillcolor=color,
        line={"color": color, "width": 1},
        opacity=0.85,
        row=4,
        col=1,
    )
    if reg_type not in seen_types:
        seen_types.add(reg_type)
        fig.add_trace(
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker={"color": color, "size": 12, "symbol": "square"},
                name=reg_type,
            ),
            row=4,
            col=1,
        )

# Track y-axis labels
for row, label in [(1, "Genes"), (2, "Coverage"), (4, "Regulatory")]:
    fig.update_yaxes(title={"text": f"<b>{label}</b>", "font": {"size": 12, "color": INK}}, row=row, col=1)
fig.update_yaxes(title={"text": "<b>Variants</b><br>Quality", "font": {"size": 12, "color": INK}}, row=3, col=1)

# Title fontsize scaled to title character length
title_text = f"EGFR Locus ({chrom}) · genome-track-multi · python · plotly · anyplot.ai"
subtitle_text = f"Multi-track genome browser — {chrom}:{view_start:,.0f}–{view_end:,.0f}"
n = len(title_text)
title_fontsize = max(11, round(16 * 67 / n)) if n > 67 else 16

# Layout
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": (f'{title_text}<br><span style="font-size:10px;color:{INK_MUTED}">{subtitle_text}</span>'),
        "font": {"size": title_fontsize, "color": INK},
        "x": 0.5,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "orientation": "h",
        "yanchor": "top",
        "y": -0.2,
        "xanchor": "center",
        "x": 0.5,
    },
    margin={"l": 90, "r": 40, "t": 70, "b": 110},
)

# X-axis (bottom track only shows labels and title)
last = len(tracks)
fig.update_xaxes(
    title={"text": "Genomic Position (bp)", "font": {"size": 12, "color": INK}},
    tickfont={"size": 10, "color": INK_SOFT},
    tickformat=",",
    range=[view_start - view_pad, view_end + view_pad],
    linecolor=INK_SOFT,
    gridcolor=GRID,
    row=last,
    col=1,
)
for row in range(1, last):
    fig.update_xaxes(
        tickfont={"size": 10}, tickformat=",", showticklabels=False, showgrid=False, linecolor=INK_SOFT, row=row, col=1
    )

# Y-axes per track (zero lines off: the track dividers draw the baselines)
fig.update_yaxes(zeroline=False)
quality_top = var_rows[VALUE].max() if var_rows[VALUE].notna().any() else 1
fig.update_yaxes(range=[-0.2, 1.4], showticklabels=False, showgrid=False, linecolor=INK_SOFT, row=1, col=1)
fig.update_yaxes(
    tickfont={"size": 10, "color": INK_SOFT}, gridcolor=GRID, gridwidth=1, linecolor=INK_SOFT, row=2, col=1
)
fig.update_yaxes(
    tickfont={"size": 10, "color": INK_SOFT},
    range=[-0.05 * quality_top, quality_top * 1.1],
    gridcolor=GRID,
    linecolor=INK_SOFT,
    row=3,
    col=1,
)
fig.update_yaxes(range=[-0.1, 1.1], showticklabels=False, showgrid=False, linecolor=INK_SOFT, row=4, col=1)

# Alternating background shading on tracks 1 and 3
for row in range(1, last + 1, 2):
    ref = "" if row == 1 else row
    fig.add_shape(
        type="rect",
        x0=0,
        x1=1,
        y0=0,
        y1=1,
        xref=f"x{ref} domain",
        yref=f"y{ref} domain",
        fillcolor=TRACK_BG,
        line={"width": 0},
        layer="below",
    )

# Colored left-edge accent strips per track
accent_colors = [EXON_COLOR, COVERAGE_COLOR, VARIANT_STYLE["SNP"][0], REGULATORY_COLOR["Promoter"]]
for row, accent in enumerate(accent_colors, start=1):
    ref = "" if row == 1 else row
    fig.add_shape(
        type="rect",
        x0=-0.005,
        x1=0.0,
        y0=0,
        y1=1,
        xref=f"x{ref} domain",
        yref=f"y{ref} domain",
        fillcolor=accent,
        line={"width": 0},
        layer="above",
    )

# Track divider lines
for row in range(1, last + 1):
    ref = "" if row == 1 else row
    fig.add_shape(
        type="line",
        x0=0,
        x1=1,
        y0=0,
        y1=0,
        xref=f"x{ref} domain",
        yref=f"y{ref} domain",
        line={"color": INK_SOFT, "width": 0.8},
    )

# Save static PNG (no rangeslider — cleaner layout)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)

# Save HTML with rangeslider for interactive navigation
fig.update_xaxes(rangeslider={"visible": True, "thickness": 0.06}, row=last, col=1)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
