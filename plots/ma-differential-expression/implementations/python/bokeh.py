"""anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

# Remove the script's own directory from sys.path so "bokeh.py" doesn't shadow the package
import os as _os
import sys as _sys


_sys.path = [p for p in _sys.path if _os.path.abspath(p) != _os.path.dirname(_os.path.abspath(__file__))]

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import (
    BasicTicker,
    ColorBar,
    ColumnDataSource,
    HoverTool,
    Label,
    LinearColorMapper,
    Range1d,
    Span,
    Title,
)
from bokeh.plotting import figure
from bokeh.resources import CDN
from bokeh.transform import transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from statsmodels.nonparametric.smoothers_lowess import lowess


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored marks on the page, as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
FC_THRESHOLD = 1  # log2 fold change of a 2-fold change
ALPHA_SIG = 0.05  # significance threshold on the p-value
TOP_N = 5  # number of top genes that get a name
LOESS_FRAC = 0.2  # share of the genes in each local fit

# Columns: set these to your table's column names
GENE = "Gene"  # role: gene_name
MEAN_EXPR = "Mean Expression (log₂)"  # role: mean_expression
LFC = "Log₂ Fold Change (M)"  # role: log_fold_change
SIGNIFICANT = "Significant"  # role: significant
PVALUE = "p-value"  # role: extra
NEG_LOG_P = "-log₁₀(p-value)"  # role: extra

# Data: simulated RNA-seq differential expression results (replace with your own table,
# for example df = pd.read_csv("deseq2_results.csv"))
np.random.seed(42)
n_genes = 15000

mean_expression = 1 + 17 * np.random.beta(2.2, 3.5, n_genes)
log_fold_change = np.random.normal(0, 0.4, n_genes)

n_de = int(n_genes * 0.08)
de_indices = np.random.choice(n_genes, n_de, replace=False)
log_fold_change[de_indices] = np.random.choice([-1, 1], n_de) * np.random.uniform(1.0, 4.0, n_de)

p_values = np.ones(n_genes)
p_values[de_indices] = 10 ** (-np.random.uniform(2, 10, n_de))
p_values[~np.isin(np.arange(n_genes), de_indices)] = np.random.uniform(0.01, 1.0, n_genes - n_de)

# Annotated genes are the strongest hits; the rest carry Ensembl-style identifiers
gene_symbols = [
    "CXCL8", "MMP9", "KRT17", "IL6", "FOSB", "SERPINE1", "CCL2", "TNFAIP6", "S100A8", "LCN2",
    "MMP1", "PTGS2", "IL1B", "SPP1", "COL1A1", "THBS1", "CYR61", "EGR1", "ATF3", "HMOX1",
    "TIMP1", "VEGFA", "CDKN1A", "GDF15", "ANGPTL4", "NR4A1", "DUSP1", "SOCS3", "IER3", "MYC",
]  # fmt: skip
gene_names = np.array([f"ENSG{100000 + i:011d}" for i in range(n_genes)])
strength = np.abs(log_fold_change) * -np.log10(np.clip(p_values, 1e-15, 1.0))
gene_names[np.argsort(-strength)[: len(gene_symbols)]] = np.random.permutation(gene_symbols)

df = pd.DataFrame(
    {
        GENE: gene_names,
        MEAN_EXPR: mean_expression,
        LFC: log_fold_change,
        SIGNIFICANT: p_values < ALPHA_SIG,
        PVALUE: p_values,
        NEG_LOG_P: -np.log10(np.clip(p_values, 1e-15, 1.0)),
    }
)

# Plot
sig = df[df[SIGNIFICANT]]
nonsig = df[~df[SIGNIFICANT]]

x_min, x_max = df[MEAN_EXPR].min(), df[MEAN_EXPR].max()
x_pad = (x_max - x_min) * 0.03
y_min, y_max = df[LFC].min(), df[LFC].max()
y_pad = (y_max - y_min) * 0.12

plot = figure(
    width=3200,
    height=1800,
    title="ma-differential-expression · python · bokeh · anyplot.ai",
    x_axis_label=MEAN_EXPR,
    y_axis_label=LFC,
    toolbar_location=None,
    x_range=Range1d(x_min - x_pad, x_max + x_pad),
    y_range=Range1d(y_min - y_pad, y_max + y_pad),
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=80,
)

# Imprint sequential ramp for significance strength (single-polarity continuous)
color_mapper = LinearColorMapper(
    palette=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], low=sig[NEG_LOG_P].min(), high=sig[NEG_LOG_P].max()
)

# Non-significant genes (muted, behind)
plot.scatter(x=MEAN_EXPR, y=LFC, source=ColumnDataSource(nonsig), size=5, color=INK_MUTED, alpha=0.12)
# Legend key for the non-significant genes, drawn at a visible alpha (the real marks are faint)
plot.scatter(x=[np.nan], y=[np.nan], size=9, color=INK_MUTED, alpha=0.7, legend_label="Not significant")

# Significant genes, colored by -log10(p)
r_sig = plot.scatter(
    x=MEAN_EXPR,
    y=LFC,
    source=ColumnDataSource(sig),
    size=9,
    color=transform(NEG_LOG_P, color_mapper),
    alpha=0.7,
    legend_label=f"Significant (n={len(sig):,})",
)

plot.add_tools(
    HoverTool(
        renderers=[r_sig],
        tooltips=[
            (GENE, f"@{{{GENE}}}"),
            ("Mean expression", f"@{{{MEAN_EXPR}}}{{0.2f}}"),
            ("Log₂ FC", f"@{{{LFC}}}{{0.2f}}"),
            (PVALUE, f"@{{{PVALUE}}}{{0.2e}}"),
        ],
    )
)

# Reference lines: M=0 (solid) and M=±threshold (dashed fold-change thresholds)
plot.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_width=2, line_alpha=0.8))
for location in (FC_THRESHOLD, -FC_THRESHOLD):
    plot.add_layout(
        Span(
            location=location,
            dimension="width",
            line_color=INK_SOFT,
            line_width=1.5,
            line_dash="dashed",
            line_alpha=0.6,
        )
    )

# LOESS trend of the fold changes along the expression axis
trend = lowess(df[LFC], df[MEAN_EXPR], frac=LOESS_FRAC, it=0, delta=0.01 * (x_max - x_min))

# Imprint lavender (position 2), distinct from the green-to-blue significance ramp
plot.line(
    x="x",
    y="y",
    source=ColumnDataSource({"x": trend[:, 0], "y": trend[:, 1]}),
    line_width=3.5,
    color=IMPRINT_PALETTE[1],
    alpha=0.85,
    legend_label="LOESS trend",
)

# Fold-change threshold labels
label_x = np.percentile(df[MEAN_EXPR], 99) * 0.88
fc_ratio = 2**FC_THRESHOLD
plot.add_layout(
    Label(
        x=label_x,
        y=FC_THRESHOLD,
        text=f"FC = {fc_ratio:g}",
        text_font_size="26pt",
        text_color=INK_SOFT,
        text_baseline="bottom",
        y_offset=5,
        text_font_style="italic",
    )
)
plot.add_layout(
    Label(
        x=label_x,
        y=-FC_THRESHOLD,
        text=f"FC = −{fc_ratio:g}",
        text_font_size="26pt",
        text_color=INK_SOFT,
        text_baseline="top",
        y_offset=-5,
        text_font_style="italic",
    )
)

# Name the top genes by |log fold change| × −log10(p)
top = sig.assign(score=sig[LFC].abs() * sig[NEG_LOG_P]).nlargest(TOP_N, "score")
for rank, (_, gene) in enumerate(top.sort_values(MEAN_EXPR).iterrows()):
    plot.add_layout(
        Label(
            x=gene[MEAN_EXPR],
            y=gene[LFC],
            text=gene[GENE],
            text_font_size="24pt",
            text_color=INK,
            text_font_style="bold",
            x_offset=16,
            y_offset=(-1) ** rank * 24,
            text_baseline="middle",
            background_fill_color=PAGE_BG,
            background_fill_alpha=0.8,
        )
    )

# Summary counts as a subtitle above the plot, clear of every gene label
n_up = int((sig[LFC] > FC_THRESHOLD).sum())
n_down = int((sig[LFC] < -FC_THRESHOLD).sum())
plot.add_layout(
    Title(
        text=f"▲ {n_up} upregulated  ·  ▼ {n_down} downregulated  (|FC| > {fc_ratio:g}, p < {ALPHA_SIG:g})",
        text_font_size="30pt",
        text_font_style="italic",
        text_color=INK_SOFT,
    ),
    "above",
)

# ColorBar for the significance gradient
plot.add_layout(
    ColorBar(
        color_mapper=color_mapper,
        ticker=BasicTicker(desired_num_ticks=6),
        label_standoff=14,
        major_label_text_font_size="26pt",
        major_label_text_color=INK_SOFT,
        title=NEG_LOG_P,
        title_text_font_size="28pt",
        title_text_font_style="italic",
        title_text_color=INK,
        title_standoff=12,
        width=30,
        location=(0, 0),
        padding=20,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=1,
    ),
    "right",
)

# Typography
plot.title.text_font_size = "50pt"
plot.title.text_color = INK
plot.xaxis.axis_label_text_font_size = "42pt"
plot.yaxis.axis_label_text_font_size = "42pt"
plot.xaxis.major_label_text_font_size = "34pt"
plot.yaxis.major_label_text_font_size = "34pt"
plot.xaxis.axis_label_text_color = INK
plot.yaxis.axis_label_text_color = INK
plot.xaxis.major_label_text_color = INK_SOFT
plot.yaxis.major_label_text_color = INK_SOFT
plot.xaxis.axis_line_color = INK_SOFT
plot.yaxis.axis_line_color = INK_SOFT
plot.xaxis.major_tick_line_color = INK_SOFT
plot.yaxis.major_tick_line_color = INK_SOFT
plot.xaxis.minor_tick_line_color = None
plot.yaxis.minor_tick_line_color = None

# Grid: y-axis only
plot.xgrid.grid_line_color = None
plot.ygrid.grid_line_color = INK
plot.ygrid.grid_line_alpha = 0.15

# Background and borders
plot.background_fill_color = PAGE_BG
plot.border_fill_color = PAGE_BG
plot.outline_line_color = None

# Legend
plot.legend.location = "top_right"
plot.legend.label_text_font_size = "30pt"
plot.legend.label_text_color = INK_SOFT
plot.legend.background_fill_color = ELEVATED_BG
plot.legend.border_line_color = INK_SOFT
plot.legend.border_line_width = 1
plot.legend.glyph_height = 40
plot.legend.glyph_width = 40
plot.legend.label_standoff = 16
plot.legend.spacing = 12
plot.legend.padding = 20
plot.legend.margin = 15

# Save: interactive HTML, then a headless Chrome screenshot at the exact canvas size
OUT_DIR = Path(__file__).parent
html_path = OUT_DIR / f"plot-{THEME}.html"
png_path = OUT_DIR / f"plot-{THEME}.png"

output_file(str(html_path))
save(plot, resources=CDN, title="MA Plot for Differential Expression")

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{html_path.resolve()}")
# Pin the viewport exactly: --window-size still reserves a phantom title bar
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so no white line shows at the anti-aliased canvas edge
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(str(png_path))
driver.quit()
