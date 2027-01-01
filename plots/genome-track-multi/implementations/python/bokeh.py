""" anyplot.ai
genome-track-multi: Genome Track Viewer
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 90/100 | Updated: 2027-01-01
"""

import os
import sys
import time
from pathlib import Path


# Remove script's own directory from sys.path so 'bokeh' resolves to the installed package
_this_dir = os.path.dirname(os.path.abspath(__file__))
if _this_dir in sys.path:
    sys.path.remove(_this_dir)

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.layouts import column
from bokeh.models import ColumnDataSource, HoverTool, Label, NumeralTickFormatter, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint palette)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: what a genome browser view means, whatever the locus
GENE_KIND, AREA_KIND, LOLLIPOP_KIND, BLOCKS_KIND = "gene", "area", "lollipop", "blocks"  # drawing kinds
KIND = {
    "genes": GENE_KIND,
    "coverage": AREA_KIND,
    "variants": LOLLIPOP_KIND,
    "regulatory": BLOCKS_KIND,
}  # track -> drawing
HEIGHT = {
    GENE_KIND: 380,
    AREA_KIND: 525,
    LOLLIPOP_KIND: 460,
    BLOCKS_KIND: 420,
}  # px per drawing kind, sums to the canvas
AXIS_TITLE = {AREA_KIND: "Read Depth", LOLLIPOP_KIND: "Quality Score"}
STRAND_ANGLE = {"+": -np.pi / 2, "-": np.pi / 2}  # triangle rotation per strand
FEATURE_COLOR = {
    "exon": IMPRINT_PALETTE[2],
    "UTR": IMPRINT_PALETTE[5],
    "SNP": IMPRINT_PALETTE[3],
    "Indel": IMPRINT_PALETTE[1],
    "Promoter": IMPRINT_PALETTE[4],
    "Enhancer": IMPRINT_PALETTE[5],
    "CTCF Binding": IMPRINT_PALETTE[6],
}
MARKER = {"SNP": ("circle", 22), "Indel": ("diamond", 24)}
EXON, UTR, GENE_BODY = "exon", "UTR", "gene"  # feature types the gene track draws
CANVAS_W, CANVAS_H = 3200, 1800
HOVER_OPEN = "<div style='font-size: 34pt; line-height: 1.3'>"  # hover text as large as the tick labels
HOVER_CLOSE = "</div>"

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
rng = np.random.default_rng(42)
chrom = "chr7"
region_start, region_end = 55_086_000, 55_212_000
exons = [
    (55_086_714, 55_087_200),
    (55_088_900, 55_089_300),
    (55_092_100, 55_092_500),
    (55_096_200, 55_096_700),
    (55_100_300, 55_100_700),
    (55_105_500, 55_105_900),
    (55_110_800, 55_111_300),
    (55_117_500, 55_118_000),
    (55_122_400, 55_122_800),
    (55_127_300, 55_127_700),
    (55_131_500, 55_131_900),
    (55_136_800, 55_137_200),
    (55_140_100, 55_140_500),
    (55_143_700, 55_144_200),
    (55_148_000, 55_148_400),
    (55_151_800, 55_152_300),
    (55_155_500, 55_155_900),
    (55_160_200, 55_160_700),
    (55_165_300, 55_165_800),
    (55_170_800, 55_171_400),
    (55_174_200, 55_174_700),
    (55_181_300, 55_181_800),
    (55_189_200, 55_189_700),
    (55_196_400, 55_196_900),
    (55_200_500, 55_201_000),
    (55_203_800, 55_205_000),
]
gene_rows = [("genes", "gene", 55_086_714, 55_205_000, "+", "GENE7A", np.nan)]
gene_rows += [("genes", "exon", s, e, "+", f"GENE7A exon {i + 1}", np.nan) for i, (s, e) in enumerate(exons)]
gene_rows += [("genes", "UTR", 55_086_714, 55_087_000, "+", "5' UTR", np.nan)]
gene_rows += [("genes", "UTR", 55_204_500, 55_205_000, "+", "3' UTR", np.nan)]

# Read depth: noisy background plus exon-enriched coverage, smoothed
n_bins = 2000
bins = np.linspace(region_start, region_end, n_bins)
depth = rng.exponential(15, n_bins)
for s, e in exons:
    inside = (bins >= s) & (bins <= e)
    depth[inside] += rng.exponential(45, inside.sum())
kernel = np.exp(-0.5 * np.linspace(-3, 3, 31) ** 2)
depth = np.clip(np.convolve(depth, kernel / kernel.sum(), mode="same"), 0, None)
bin_width = int(bins[1] - bins[0])
cov_rows = [
    ("coverage", "read depth", int(b), int(b) + bin_width, ".", "", d) for b, d in zip(bins, depth, strict=True)
]

variants = [
    (55_088_100, "SNP"),
    (55_092_300, "SNP"),
    (55_100_500, "SNP"),
    (55_111_000, "SNP"),
    (55_118_200, "SNP"),
    (55_127_500, "SNP"),
    (55_137_000, "SNP"),
    (55_144_000, "SNP"),
    (55_155_700, "SNP"),
    (55_165_500, "SNP"),
    (55_174_400, "SNP"),
    (55_189_500, "SNP"),
    (55_196_700, "SNP"),
    (55_201_200, "SNP"),
    (55_105_700, "Indel"),
    (55_140_300, "Indel"),
    (55_152_100, "Indel"),
    (55_160_400, "Indel"),
    (55_181_500, "Indel"),
    (55_170_900, "Indel"),
]
quality = rng.uniform(20, 100, len(variants))
var_rows = [
    ("variants", kind, pos, pos + 1, ".", f"{chrom}:{pos:,}", q)
    for (pos, kind), q in zip(variants, quality, strict=True)
]

regulatory = [
    (55_086_000, 55_086_600, "Promoter"),
    (55_094_000, 55_095_500, "Enhancer"),
    (55_113_000, 55_114_500, "Enhancer"),
    (55_133_500, 55_135_000, "CTCF Binding"),
    (55_157_000, 55_158_500, "Enhancer"),
    (55_176_000, 55_177_500, "Promoter"),
    (55_193_000, 55_194_500, "CTCF Binding"),
    (55_207_000, 55_209_000, "Enhancer"),
]
reg_rows = [("regulatory", kind, s, e, ".", kind, np.nan) for s, e, kind in regulatory]

df = pd.DataFrame(
    gene_rows + cov_rows + var_rows + reg_rows, columns=[TRACK, FEATURE_TYPE, START, END, STRAND, LABEL, VALUE]
)
df.insert(0, CHROMOSOME, chrom)

# Plot: reads only df and the constants above
tracks = list(df[TRACK].dropna().unique())
chrom_name = df[CHROMOSOME].iloc[0]
span = df[END].max() - df[START].min()
pad = span * 0.02
x_lo, x_hi = df[START].min() - pad, df[END].max() + pad
shared_x_range = Range1d(start=x_lo, end=x_hi)
label_x = x_lo + span * 0.014  # track label sits just inside the left edge
BL, BR = 240, 60  # min_border_left / right: y-axis label + tick labels at 42pt + 34pt

panels = []
exon_rows = df[df[FEATURE_TYPE] == EXON]
for k, track in enumerate(tracks):
    kind = KIND.get(track, BLOCKS_KIND)
    rows = df[df[TRACK] == track]
    is_first, is_last = k == 0, k == len(tracks) - 1
    scale = (CANVAS_H - 15 * (len(tracks) - 1)) / sum(HEIGHT[KIND.get(t, BLOCKS_KIND)] for t in tracks)
    p = figure(
        width=CANVAS_W,
        height=round(HEIGHT[kind] * scale),
        x_range=shared_x_range,
        tools="",
        toolbar_location=None,
        title="genome-track-multi · python · bokeh · anyplot.ai" if is_first else None,
        min_border_top=140 if is_first else 5,
        min_border_bottom=170 if is_last else 5,
        min_border_left=BL,
        min_border_right=BR,
    )
    track_label_y = None

    if kind == GENE_KIND:
        p.y_range = Range1d(-1.8, 2.6)
        track_label_y = 1.5
        backbone = rows[rows[FEATURE_TYPE] == GENE_BODY]
        p.segment(x0=backbone[START], y0=0, x1=backbone[END], y1=0, line_color=INK_SOFT, line_width=3)
        exon_src = ColumnDataSource(rows[rows[FEATURE_TYPE] == EXON])
        p.quad(
            left=START,
            right=END,
            top=0.5,
            bottom=-0.5,
            source=exon_src,
            fill_color=FEATURE_COLOR["exon"],
            line_color=PAGE_BG,
            line_width=1.5,
            alpha=0.9,
        )
        utr = rows[rows[FEATURE_TYPE] == UTR]
        p.quad(
            left=utr[START],
            right=utr[END],
            top=0.25,
            bottom=-0.25,
            fill_color=FEATURE_COLOR["UTR"],
            line_color=PAGE_BG,
            line_width=1,
            alpha=0.8,
        )
        # Strand direction triangles along each gene's backbone
        for _, g in backbone.iterrows():
            xs = np.arange(g[START] + span * 0.03, g[END] - span * 0.03, span * 0.044)
            p.scatter(
                x=xs,
                y=0,
                size=16,
                angle=STRAND_ANGLE[g[STRAND]],
                marker="triangle",
                fill_color=INK_MUTED,
                line_color=None,
                alpha=0.55,
            )
            p.text(
                x=[(g[START] + g[END]) / 2],
                y=[1.1],
                text=[f"{g[LABEL]} ({g[STRAND]})"],
                text_font_size="28pt",
                text_align="center",
                text_color=INK,
                text_font_style="italic",
            )
        p.yaxis.visible = False
        p.ygrid.grid_line_color = None

    else:
        value_top = rows[VALUE].max() * 1.1 if rows[VALUE].notna().any() else 1.0
        if kind in (AREA_KIND, LOLLIPOP_KIND):
            p.y_range = Range1d(0, value_top)
            track_label_y = value_top * 0.88
            # Subtle exon position shading ties this track to the gene structure
            p.quad(
                left=exon_rows[START],
                right=exon_rows[END],
                top=value_top,
                bottom=0,
                fill_color=FEATURE_COLOR["exon"],
                fill_alpha=0.06,
                line_color=None,
            )
            p.yaxis.axis_label = AXIS_TITLE[kind]
            p.yaxis.axis_label_text_font_size = "42pt"
            p.yaxis.axis_label_text_font_style = "normal"
            p.yaxis.axis_label_text_color = INK
            p.yaxis.major_label_text_font_size = "34pt"
            p.yaxis.major_label_text_color = INK_SOFT
            p.yaxis.axis_line_color = INK_SOFT
            p.yaxis.minor_tick_line_color = None
            p.yaxis.major_tick_line_color = INK_SOFT
            p.ygrid.grid_line_color = INK
            p.ygrid.grid_line_alpha = 0.15
            p.ygrid.grid_line_dash = [4, 4]
        else:
            p.y_range = Range1d(-1.2, 3.0)
            track_label_y = 2.1
            p.yaxis.visible = False
            p.ygrid.grid_line_color = None

        if kind == AREA_KIND:
            src = ColumnDataSource(
                {
                    "x": rows[START],
                    "y": rows[VALUE],
                    "pos_fmt": [f"{v:,.0f}" for v in rows[START]],
                    "depth_fmt": [f"{v:.1f}" for v in rows[VALUE]],
                }
            )
            p.varea(x="x", y1=0, y2="y", source=src, fill_color=IMPRINT_PALETTE[0], fill_alpha=0.30)
            depth_line = p.line(x="x", y="y", source=src, line_color=IMPRINT_PALETTE[0], line_width=2.5, alpha=0.9)
            p.add_tools(
                HoverTool(
                    renderers=[depth_line],
                    tooltips=f"{HOVER_OPEN}<b>Position:</b> @pos_fmt<br><b>Depth:</b> @depth_fmt×{HOVER_CLOSE}",
                    mode="vline",
                )
            )

        elif kind == LOLLIPOP_KIND:
            p.segment(x0=rows[START], y0=0, x1=rows[START], y1=rows[VALUE], line_color=INK_MUTED, line_width=2)
            hover_glyphs = []
            for i, (ftype, group) in enumerate(rows.groupby(FEATURE_TYPE, sort=False)):
                marker, size = MARKER.get(ftype, ("circle", 22))
                src = ColumnDataSource(
                    {
                        "x": group[START],
                        "y": group[VALUE],
                        "type": group[FEATURE_TYPE],
                        "pos_fmt": [f"{v:,.0f}" for v in group[START]],
                        "qual_fmt": [f"{v:.1f}" for v in group[VALUE]],
                    }
                )
                hover_glyphs.append(
                    p.scatter(
                        x="x",
                        y="y",
                        source=src,
                        size=size,
                        marker=marker,
                        color=FEATURE_COLOR.get(ftype, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
                        alpha=0.9,
                        line_color=PAGE_BG,
                        line_width=2,
                        legend_label=str(ftype),
                    )
                )
            p.add_tools(
                HoverTool(
                    renderers=hover_glyphs,
                    tooltips=f"{HOVER_OPEN}<b>Type:</b> @type<br><b>Position:</b> @pos_fmt<br><b>Quality:</b> @qual_fmt{HOVER_CLOSE}",
                )
            )

        else:
            hover_glyphs = []
            for i, (ftype, group) in enumerate(rows.groupby(FEATURE_TYPE, sort=False)):
                src = ColumnDataSource(
                    {
                        "left": group[START],
                        "right": group[END],
                        "type": group[FEATURE_TYPE],
                        "start_fmt": [f"{v:,.0f}" for v in group[START]],
                        "end_fmt": [f"{v:,.0f}" for v in group[END]],
                    }
                )
                hover_glyphs.append(
                    p.quad(
                        left="left",
                        right="right",
                        top=0.55,
                        bottom=-0.55,
                        source=src,
                        fill_color=FEATURE_COLOR.get(ftype, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
                        line_color=PAGE_BG,
                        line_width=2,
                        alpha=0.9,
                        legend_label=str(ftype),
                    )
                )
            p.add_tools(
                HoverTool(
                    renderers=hover_glyphs,
                    tooltips=f"{HOVER_OPEN}<b>Type:</b> @type<br><b>Start:</b> @start_fmt<br><b>End:</b> @end_fmt{HOVER_CLOSE}",
                )
            )

        if p.legend:
            p.legend.label_text_font_size = "34pt"
            p.legend.label_text_color = INK_SOFT
            p.legend.glyph_height = 40
            p.legend.glyph_width = 40
            p.legend.label_standoff = 16
            p.legend.spacing = 12
            p.legend.padding = 20
            p.legend.background_fill_alpha = 0.9
            p.legend.background_fill_color = ELEVATED_BG
            p.legend.border_line_color = INK_SOFT
            p.legend.location = "top_right"
            if kind == BLOCKS_KIND:
                p.legend.orientation = "horizontal"

    # Track label on the left of the panel
    p.add_layout(
        Label(
            x=label_x,
            y=track_label_y,
            text=str(track).capitalize(),
            text_font_size="34pt",
            text_color=INK_SOFT,
            text_font_style="bold",
        )
    )

    # Chrome: only the last track carries the shared position axis
    p.xaxis.visible = is_last
    if is_last:
        p.xaxis.axis_label = f"Genomic Position ({chrom_name})"
        p.xaxis.axis_label_text_font_size = "42pt"
        p.xaxis.axis_label_text_font_style = "normal"
        p.xaxis.axis_label_text_color = INK
        p.xaxis.major_label_text_font_size = "34pt"
        p.xaxis.major_label_text_color = INK_SOFT
        p.xaxis.formatter = NumeralTickFormatter(format="0,0")
        p.xaxis.axis_line_width = 2
        p.xaxis.axis_line_color = INK_SOFT
        p.xaxis.minor_tick_line_color = None
        p.xaxis.major_tick_line_color = INK_SOFT
    p.xgrid.grid_line_color = None
    if is_first:
        p.title.text_font_size = "50pt"
        p.title.text_color = INK
    p.background_fill_color = PAGE_BG
    p.border_fill_color = PAGE_BG
    p.outline_line_color = None
    panels.append(p)

layout = column(*panels, spacing=5)

# Save interactive HTML
output_file(f"plot-{THEME}.html")
save(layout)

# Screenshot with headless Chrome via Selenium — avoids broken export_png chromedriver path.
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={CANVAS_W},{CANVAS_H}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(CANVAS_W, CANVAS_H)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride",
    {"width": CANVAS_W, "height": CANVAS_H, "deviceScaleFactor": 1, "mobile": False},
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
