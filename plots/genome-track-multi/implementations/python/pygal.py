""" anyplot.ai
genome-track-multi: Genome Track Viewer
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import importlib
import os
import re
import sys

import numpy as np
import pandas as pd


# Script filename matches library name; use importlib to avoid circular import
_script_dir = sys.path[0]
sys.path.remove(_script_dir)
pygal = importlib.import_module("pygal")
Style = importlib.import_module("pygal.style").Style
cairosvg = importlib.import_module("cairosvg")
sys.path.insert(0, _script_dir)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COV_STROKE = "#007A59"  # darker green for the coverage fill edge

# Constants
STRAND_SIGN = {"+": 1, "-": -1}  # chevron direction per strand
STRAND_GLYPH = {"+": "+", "-": "−"}
TRACK_ACCENTS = [IMPRINT_PALETTE[2], IMPRINT_PALETTE[0], IMPRINT_PALETTE[4], IMPRINT_PALETTE[5]]
GENE_CLR = IMPRINT_PALETTE[2]  # blue: gene structure (reference)
COV_CLR = IMPRINT_PALETTE[0]  # brand green: first series
# Semantic colors by feature type, with a palette fallback for unknown types
SEMANTIC = {
    "SNP": IMPRINT_PALETTE[4],  # red: mutation
    "Indel": IMPRINT_PALETTE[1],
    "Promoter": IMPRINT_PALETTE[3],
    "Enhancer": IMPRINT_PALETTE[5],
    "CTCF": IMPRINT_PALETTE[6],
}
TICK_INTERVAL = 20_000  # bp between position ticks and grid lines
QUALITY_TOP = 100  # variant quality scale: 0 to 100

# Columns: set these to your table's column names
CHROM = "chromosome"  # role: chromosome
START = "Start (bp)"  # role: start
END = "End (bp)"  # role: end
TRACK = "track"  # role: track
FEATURE = "feature_type"  # role: feature_type
VALUE = "Depth or quality"  # role: value
STRAND = "strand"  # role: strand
LABEL = "Feature name"  # role: label

# Data: replace this block with your own table of features, for example df = pd.read_csv("features.csv")
# DVKN2: an invented gene on chromosome 17 (minus strand), 23 exons over ~83 kb
np.random.seed(42)
exons = [
    (41_196_312, 41_197_819),
    (41_199_659, 41_199_720),
    (41_203_079, 41_203_134),
    (41_209_068, 41_209_152),
    (41_215_349, 41_215_390),
    (41_219_624, 41_219_712),
    (41_222_944, 41_223_255),
    (41_226_347, 41_226_538),
    (41_228_504, 41_228_592),
    (41_234_415, 41_234_592),
    (41_238_000, 41_238_200),
    (41_242_961, 41_243_049),
    (41_246_877, 41_246_956),
    (41_249_260, 41_249_338),
    (41_251_791, 41_251_897),
    (41_256_139, 41_256_278),
    (41_258_473, 41_258_535),
    (41_267_742, 41_267_796),
    (41_270_711, 41_270_795),
    (41_273_218, 41_273_341),
    (41_276_033, 41_276_132),
    (41_277_186, 41_277_468),
    (41_278_200, 41_279_374),
]
cov_pos = np.linspace(41_150_000, 41_310_000, 500).round().astype(int)
cov_base = np.random.poisson(25, len(cov_pos)).astype(float)
for exon_start, exon_end in exons:
    in_exon = (cov_pos >= exon_start) & (cov_pos <= exon_end)
    cov_base[in_exon] += np.random.poisson(55, in_exon.sum())
cov_depth = np.convolve(cov_base, np.ones(5) / 5, mode="same")
variants = [  # (position, type, quality)
    (41_197_000, "SNP", 92),
    (41_199_700, "SNP", 85),
    (41_203_100, "Indel", 62),
    (41_209_100, "SNP", 78),
    (41_215_370, "SNP", 95),
    (41_219_660, "SNP", 88),
    (41_223_100, "Indel", 55),
    (41_234_480, "SNP", 91),
    (41_243_000, "SNP", 75),
    (41_249_300, "SNP", 82),
    (41_256_200, "SNP", 97),
    (41_267_770, "Indel", 68),
    (41_277_200, "SNP", 89),
]
regulatory = [  # (start, end, type)
    (41_277_800, 41_281_000, "Promoter"),
    (41_170_000, 41_175_000, "Enhancer"),
    (41_225_000, 41_229_000, "Enhancer"),
    (41_260_000, 41_264_000, "Enhancer"),
    (41_300_000, 41_304_000, "CTCF"),
]
rows = [("chr17", s, e, "Genes", "exon", np.nan, "-", "DVKN2") for s, e in exons]
rows += [
    ("chr17", int(s), int(e), "Coverage", "depth", float(d), ".", "")
    for s, e, d in zip(cov_pos, np.append(cov_pos[1:], cov_pos[-1]), cov_depth, strict=True)
]
rows += [("chr17", p, p, "Variants", t, float(q), ".", "") for p, t, q in variants]
rows += [("chr17", s, e, "Regulatory", t, np.nan, ".", t) for s, e, t in regulatory]
df = pd.DataFrame(rows, columns=[CHROM, START, END, TRACK, FEATURE, VALUE, STRAND, LABEL])

# Plot: reads only df and the constants above
TRACK_ORDER = list(dict.fromkeys(df[TRACK]))  # top to bottom, as the table lists them
TRACK_ORDER = TRACK_ORDER[:4]  # the layout has gene, coverage, variant and regulatory tracks
genes, cov, var, reg = (df[df[TRACK] == name] for name in TRACK_ORDER)
cov = cov.dropna(subset=[VALUE])  # a missing depth stays missing
var = var.dropna(subset=[VALUE])

chrom = df[CHROM].iloc[0]
region_start = int(df[START].min())
region_end = int(df[END].max())
region_length = region_end - region_start
gene_name = genes[LABEL].iloc[0]
gene_strand = genes[STRAND].iloc[0]
gene_span = int(genes[END].max() - genes[START].min())

# Layout: 3200 x 1800 composite SVG
WIDTH = 3200
HEIGHT = 1800
MARGIN_LEFT = 380
MARGIN_RIGHT = 100
MARGIN_TOP = 170
MARGIN_BOTTOM = 190
PLOT_W = WIDTH - MARGIN_LEFT - MARGIN_RIGHT
PLOT_H = HEIGHT - MARGIN_TOP - MARGIN_BOTTOM
N_TRACKS = len(TRACK_ORDER)
TRACK_GAP = 20
TRACK_H = (PLOT_H - (N_TRACKS - 1) * TRACK_GAP) / N_TRACKS

PYGAL_PAD = 1 / 52  # pygal internal margin fraction per side

# Positions as fractions of the region, shared by every pygal chart
cov_norm = (cov[START].to_numpy() - region_start) / region_length
var_norm = (var[START].to_numpy() - region_start) / region_length
var_types = list(dict.fromkeys(var[FEATURE]))
reg_types = list(dict.fromkeys(reg[FEATURE]))
var_colors = [SEMANTIC.get(t, IMPRINT_PALETTE[i]) for i, t in enumerate(var_types)]
reg_colors = [SEMANTIC.get(t, IMPRINT_PALETTE[i]) for i, t in enumerate(reg_types)]
var_clr = dict(zip(var_types, var_colors, strict=False))


def track_style(colors):
    return Style(
        background="transparent",
        plot_background="transparent",
        foreground=INK,
        foreground_strong=INK,
        foreground_subtle="transparent",
        guide_stroke_color=INK_MUTED,
        major_guide_stroke_color=INK_MUTED,
        colors=tuple(colors),
        font_family="sans-serif",
        tooltip_font_size=18,
    )


# pygal reads the tooltip box, its legend line and x label from the theme's transparent tokens: fill them explicitly
TOOLTIP_CSS = (
    "inline:"
    f".tooltip rect{{fill:{ELEVATED_BG} !important;stroke:{INK_MUTED} !important;stroke-width:1.5 !important}}"
    f".tooltip .legend{{fill:{INK_SOFT} !important}}"
    f".tooltip .label,.tooltip .value,.tooltip .x_label{{fill:{INK} !important}}"
)


def bp_text(norm_x):
    return f"{round(region_start + norm_x * region_length):,} bp"


track_args = {
    "width": int(PLOT_W),
    "height": int(TRACK_H),
    "show_legend": False,
    "show_x_labels": False,
    "show_y_labels": False,
    "show_x_guides": False,
    "show_y_guides": False,
    "margin": 0,
    "css": ["file://style.css", "file://graph.css", TOOLTIP_CSS],
}

# Coverage: pygal.XY fill + hermite interpolation
cov_max = float(cov[VALUE].max())
cov_chart = pygal.XY(
    **track_args,
    style=track_style([COV_CLR]),
    fill=True,
    interpolate="hermite",
    dots_size=0,
    stroke_style={"width": 2, "color": COV_STROKE},
    range=(0, cov_max * 1.05),
)
cov_chart.add(
    "Read Depth",
    [{"value": (float(nx), float(v)), "label": f"Depth {v:.0f}x"} for nx, v in zip(cov_norm, cov[VALUE], strict=True)],
    formatter=lambda point: bp_text(point[0]),
)
cov_svg_raw = cov_chart.render(is_unicode=True)

# Variants: pygal.XY scatter, one series per variant type
var_top = QUALITY_TOP * 1.05
var_chart = pygal.XY(
    **track_args, style=track_style(var_colors), dots_size=10, stroke=False, range=(0, var_top), xrange=(0, 1)
)
for vtype in var_types:
    pick = (var[FEATURE] == vtype).to_numpy()
    var_chart.add(
        vtype,
        [
            {"value": (float(nx), float(q)), "label": f"Quality {q:.0f}"}
            for nx, q in zip(var_norm[pick], var[VALUE][pick], strict=True)
        ],
        formatter=lambda point: bp_text(point[0]),
    )
var_svg_raw = var_chart.render(is_unicode=True)

# Regulatory: pygal.Histogram for interval bars, one series per element type
BAR_HEIGHT = 1.0
reg_chart = pygal.Histogram(**track_args, style=track_style(reg_colors), range=(0, BAR_HEIGHT * 2.2))
for k, rtype in enumerate(reg_types):
    pick = reg[reg[FEATURE] == rtype]
    bars = [
        (BAR_HEIGHT, (s - region_start) / region_length, (e - region_start) / region_length)
        for s, e in zip(pick[START], pick[END], strict=True)
    ]
    if k == 0:  # zero-height bars at both ends lock the histogram x-range
        bars += [(0, 0.0, 0.001), (0, 0.999, 1.0)]
    reg_chart.add(rtype, bars, formatter=lambda bar: f"{bp_text(bar[1])[:-3]}–{bp_text(bar[2])}")
reg_svg_raw = reg_chart.render(is_unicode=True)

# Viewbox padding for embedding pygal SVGs
pad_x = PLOT_W * PYGAL_PAD
pad_y = TRACK_H * PYGAL_PAD
vb_w = PLOT_W - 2 * pad_x
vb_h = TRACK_H - 2 * pad_y


def embed_pygal_svg(raw_svg, track_y):
    svg = re.sub(r"<\?xml[^?]*\?>\s*", "", raw_svg)
    svg = re.sub(r"<!DOCTYPE[^>]*>\s*", "", svg)
    svg_id = re.search(r'id="([^"]+)"', svg).group(1)
    return re.sub(
        r"<svg[^>]*>",
        f'<svg id="{svg_id}" class="pygal-chart" '
        f'x="{MARGIN_LEFT}" y="{track_y:.0f}" overflow="visible" '
        f'width="{PLOT_W}" height="{TRACK_H:.0f}" '
        f'viewBox="{pad_x:.2f} {pad_y:.2f} {vb_w:.2f} {vb_h:.2f}">',
        svg,
        count=1,
    )


def x_of(pos):
    return MARGIN_LEFT + (pos - region_start) / region_length * PLOT_W


# Composite SVG
parts = []
parts.append(
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'xmlns:xlink="http://www.w3.org/1999/xlink" '
    f'width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">'
)
parts.append(f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{PAGE_BG}"/>')

# Clip path constrains track label text to the plot area
parts.append(
    f"<defs>"
    f'<clipPath id="plotArea">'
    f'<rect x="{MARGIN_LEFT}" y="{MARGIN_TOP}" width="{PLOT_W}" height="{PLOT_H}"/>'
    f"</clipPath>"
    f'<linearGradient id="hdr" x1="0" y1="0" x2="1" y2="0">'
    f'<stop offset="0%" stop-color="{TRACK_ACCENTS[0]}" stop-opacity="0"/>'
    f'<stop offset="25%" stop-color="{TRACK_ACCENTS[0]}" stop-opacity="0.8"/>'
    f'<stop offset="55%" stop-color="{TRACK_ACCENTS[1]}" stop-opacity="0.8"/>'
    f'<stop offset="80%" stop-color="{TRACK_ACCENTS[2]}" stop-opacity="0.8"/>'
    f'<stop offset="100%" stop-color="{TRACK_ACCENTS[2]}" stop-opacity="0"/>'
    f"</linearGradient>"
    f"</defs>"
)

# Title area
title = f"{gene_name} Gene Region ({chrom}) · genome-track-multi · python · pygal · anyplot.ai"
title_fs = max(44, round(66 * 67 / len(title)))
parts.append(
    f'<text x="{WIDTH / 2}" y="68" font-family="sans-serif" font-size="{title_fs}" '
    f'fill="{INK}" text-anchor="middle" font-weight="bold">{title}</text>'
)
parts.append(
    f'<text x="{WIDTH / 2}" y="112" font-family="sans-serif" font-size="38" '
    f'fill="{INK_MUTED}" text-anchor="middle" font-style="italic">'
    f"{gene_name} — {len(genes)} exons, ~{gene_span / 1000:.0f} kb</text>"
)
parts.append(f'<line x1="{WIDTH * 0.15}" y1="132" x2="{WIDTH * 0.85}" y2="132" stroke="url(#hdr)" stroke-width="3"/>')

# Track backgrounds, accent strips, labels
track_bgrounds = [PAGE_BG, ELEVATED_BG] * N_TRACKS
for i, track_name in enumerate(TRACK_ORDER):
    ty = MARGIN_TOP + i * (TRACK_H + TRACK_GAP)
    parts.append(
        f'<rect x="{MARGIN_LEFT}" y="{ty:.0f}" width="{PLOT_W}" height="{TRACK_H:.0f}" fill="{track_bgrounds[i]}"/>'
    )
    parts.append(
        f'<rect x="{MARGIN_LEFT}" y="{ty:.0f}" width="5" height="{TRACK_H:.0f}" '
        f'fill="{TRACK_ACCENTS[i % len(TRACK_ACCENTS)]}"/>'
    )
    parts.append(
        f'<text x="{MARGIN_LEFT - 14}" y="{ty + TRACK_H / 2 + 15:.0f}" '
        f'font-family="sans-serif" font-size="56" fill="{INK_SOFT}" '
        f'text-anchor="end" font-weight="bold">{track_name}</text>'
    )

# Track separators
for i in range(1, N_TRACKS):
    sy = MARGIN_TOP + i * (TRACK_H + TRACK_GAP) - TRACK_GAP / 2
    parts.append(
        f'<line x1="{MARGIN_LEFT}" y1="{sy:.0f}" '
        f'x2="{MARGIN_LEFT + PLOT_W}" y2="{sy:.0f}" '
        f'stroke="{INK_MUTED}" stroke-width="1" stroke-opacity="0.35"/>'
    )

# Vertical position grid lines (shared across all tracks)
tick_start = ((region_start // TICK_INTERVAL) + 1) * TICK_INTERVAL
tick_positions = range(tick_start, region_end, TICK_INTERVAL)
for tick_pos in tick_positions:
    tx = x_of(tick_pos)
    parts.append(
        f'<line x1="{tx:.1f}" y1="{MARGIN_TOP}" x2="{tx:.1f}" '
        f'y2="{MARGIN_TOP + PLOT_H}" stroke="{INK_MUTED}" '
        f'stroke-width="0.8" stroke-dasharray="4,4" stroke-opacity="0.3"/>'
    )

# Track 1: gene structure (exons, intron line, strand chevrons)
gene_cy = MARGIN_TOP + TRACK_H / 2
gene_x1 = x_of(genes[START].min())
gene_x2 = x_of(genes[END].max())
parts.append(
    f'<line x1="{gene_x1:.1f}" y1="{gene_cy:.1f}" x2="{gene_x2:.1f}" '
    f'y2="{gene_cy:.1f}" stroke="{GENE_CLR}" stroke-width="2.5"/>'
)

exon_h = TRACK_H * 0.46
for es, ee in zip(genes[START], genes[END], strict=True):
    ex1 = x_of(es)
    ew = max(x_of(ee) - ex1, 7)
    parts.append(
        f'<rect x="{ex1:.1f}" y="{gene_cy - exon_h / 2:.1f}" width="{ew:.1f}" '
        f'height="{exon_h:.1f}" fill="{GENE_CLR}" rx="2">'
        f"<title>Exon: {es:,}–{ee:,}</title></rect>"
    )

# Strand chevrons at intron positions: pointing left on the minus strand, right on the plus strand
point = STRAND_SIGN.get(gene_strand, 1)
n_chevrons = 12
for j in range(1, n_chevrons + 1):
    ax = gene_x2 - j * PLOT_W / (n_chevrons + 2)
    if ax > gene_x1 + 20:
        gpos = region_start + (ax - MARGIN_LEFT) / PLOT_W * region_length
        if not ((genes[START] <= gpos) & (gpos <= genes[END])).any():
            parts.append(
                f'<path d="M{ax - point * 16:.1f},{gene_cy + 12:.1f} '
                f"L{ax + point * 16:.1f},{gene_cy:.1f} "
                f'L{ax - point * 16:.1f},{gene_cy - 12:.1f}" fill="none" '
                f'stroke="{GENE_CLR}" stroke-width="4" stroke-linejoin="round"/>'
            )

parts.append(
    f'<text x="{(gene_x1 + gene_x2) / 2:.1f}" '
    f'y="{gene_cy - exon_h / 2 - 16:.1f}" '
    f'font-family="sans-serif" font-size="40" fill="{GENE_CLR}" '
    f'text-anchor="middle" font-style="italic" font-weight="600">{gene_name}</text>'
)
parts.append(
    f'<text x="{gene_x2 + 22:.1f}" y="{gene_cy + 12:.1f}" '
    f'font-family="sans-serif" font-size="44" fill="{GENE_CLR}" '
    f'font-weight="bold">({STRAND_GLYPH.get(gene_strand, gene_strand)})</text>'
)

# Track 2: coverage (embedded pygal.XY) with its own 0 baseline
cov_ty = MARGIN_TOP + 1 * (TRACK_H + TRACK_GAP)
parts.append(embed_pygal_svg(cov_svg_raw, cov_ty))
for tick_val in [0, int(cov_max)]:
    tick_y = cov_ty + TRACK_H * (1 - tick_val / (cov_max * 1.05))
    parts.append(
        f'<text x="{MARGIN_LEFT - 8}" y="{tick_y + 6:.1f}" '
        f'font-family="sans-serif" font-size="44" fill="{INK_SOFT}" '
        f'text-anchor="end" font-weight="500">{tick_val}x</text>'
    )

# Track 3: variant lollipops (stems from the baseline, pygal.XY heads)
var_ty = MARGIN_TOP + 2 * (TRACK_H + TRACK_GAP)
base_y = var_ty + TRACK_H
parts.append(
    f'<line x1="{MARGIN_LEFT}" y1="{base_y:.1f}" x2="{MARGIN_LEFT + PLOT_W}" y2="{base_y:.1f}" '
    f'stroke="{INK_MUTED}" stroke-width="2" stroke-opacity="0.6"/>'
)
for vpos, vtype, vq in zip(var[START], var[FEATURE], var[VALUE], strict=True):
    vy = var_ty + TRACK_H * (1 - vq / var_top)
    parts.append(
        f'<line x1="{x_of(vpos):.1f}" y1="{base_y:.1f}" x2="{x_of(vpos):.1f}" y2="{vy:.1f}" '
        f'stroke="{var_clr[vtype]}" stroke-width="3"/>'
    )
parts.append(embed_pygal_svg(var_svg_raw, var_ty))
for q in (0, QUALITY_TOP):
    qy = var_ty + TRACK_H * (1 - q / var_top)
    parts.append(
        f'<text x="{MARGIN_LEFT - 8}" y="{min(qy, base_y - 4) + 6:.1f}" '
        f'font-family="sans-serif" font-size="44" fill="{INK_SOFT}" '
        f'text-anchor="end" font-weight="500">{q}</text>'
    )
parts.append(
    f'<text x="{MARGIN_LEFT - 150}" y="{var_ty + 50:.1f}" font-family="sans-serif" '
    f'font-size="44" fill="{INK_SOFT}" text-anchor="end" font-style="italic">Quality</text>'
)

vleg_x = MARGIN_LEFT + PLOT_W - 480
vleg_y = var_ty + 40
for j, vtype in enumerate(var_types):
    parts.append(f'<circle cx="{vleg_x + j * 190}" cy="{vleg_y}" r="10" fill="{var_clr[vtype]}"/>')
    parts.append(
        f'<text x="{vleg_x + j * 190 + 24}" y="{vleg_y + 14}" font-family="sans-serif" '
        f'font-size="44" fill="{INK_SOFT}">{vtype}</text>'
    )

# Track 4: regulatory elements (embedded pygal.Histogram)
reg_ty = MARGIN_TOP + 3 * (TRACK_H + TRACK_GAP)
parts.append(embed_pygal_svg(reg_svg_raw, reg_ty))

parts.append('<g clip-path="url(#plotArea)">')
for rs, re_, rtype in zip(reg[START], reg[END], reg[FEATURE], strict=True):
    rx1, rx2 = x_of(rs), x_of(re_)
    mid_x = (rx1 + rx2) / 2
    # Start-anchor the label when the element center is near the plot's left edge
    # so the clip path does not cut it off
    if mid_x - MARGIN_LEFT < 60:
        label_x, anchor = rx2 + 4, "start"
    else:
        label_x, anchor = mid_x, "middle"
    parts.append(
        f'<text x="{label_x:.1f}" y="{reg_ty + 150:.1f}" '
        f'font-family="sans-serif" font-size="44" fill="{INK_MUTED}" '
        f'text-anchor="{anchor}">{rtype}</text>'
    )
parts.append("</g>")

rlx = MARGIN_LEFT + PLOT_W - 960
rly = reg_ty + 50
for j, rtype in enumerate(reg_types):
    lx = rlx + j * 320
    parts.append(f'<rect x="{lx}" y="{rly - 10}" width="22" height="22" fill="{reg_colors[j]}" rx="2"/>')
    parts.append(
        f'<text x="{lx + 32}" y="{rly + 12}" font-family="sans-serif" font-size="44" fill="{INK_SOFT}">{rtype}</text>'
    )

# X-axis ticks and labels
xay = MARGIN_TOP + PLOT_H + 8
for tick_pos in tick_positions:
    tx = x_of(tick_pos)
    parts.append(
        f'<line x1="{tx:.1f}" y1="{xay}" x2="{tx:.1f}" y2="{xay + 10}" stroke="{INK_SOFT}" stroke-width="1.5"/>'
    )
    parts.append(
        f'<text x="{tx:.1f}" y="{xay + 52}" font-family="sans-serif" '
        f'font-size="44" fill="{INK_SOFT}" text-anchor="middle">'
        f"{tick_pos / 1_000_000:.2f} Mb</text>"
    )

parts.append(
    f'<text x="{MARGIN_LEFT + PLOT_W / 2}" y="{xay + 112}" '
    f'font-family="sans-serif" font-size="56" fill="{INK}" '
    f'text-anchor="middle" font-weight="500">Genomic Position ({chrom})</text>'
)

parts.append("</svg>")
svg_output = "\n".join(parts)

# Save PNG: cairosvg renders at the declared 3200x1800 SVG dimensions
cairosvg.svg2png(
    bytestring=svg_output.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=WIDTH, output_height=HEIGHT
)

# Save HTML with pygal interactive tooltips
html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>genome-track-multi - pygal</title>
    <style>
        body {{ margin: 0; display: flex; justify-content: center; align-items: center;
               min-height: 100vh; background: {PAGE_BG}; }}
        .chart {{ max-width: 100%; height: auto; }}
    </style>
</head>
<body>
    <figure class="chart">
        {svg_output}
    </figure>
</body>
</html>
"""

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as fout:
    fout.write(html_content)
