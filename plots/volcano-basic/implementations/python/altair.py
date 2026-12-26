"""anyplot.ai
volcano-basic: Volcano Plot for Statistical Significance
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FC_THRESHOLD = 1.0  # |log2 fold change| of 1 is a 2-fold change
P_THRESHOLD = 1.3  # -log10(0.05)
UP, DOWN, NOT_SIGNIFICANT = "Up-regulated", "Down-regulated", "Not significant"
STATUS_COLORS = {
    UP: IMPRINT_PALETTE[4],
    DOWN: IMPRINT_PALETTE[2],
    NOT_SIGNIFICANT: MUTED,
}  # semantic: red up, blue down
COLORED_OPACITY, GRAY_OPACITY = 0.85, 0.08  # a colored point outweighs a gray one

# Columns: set these to your table's column names
GENE = "Locus tag"  # role: label
LOG2FC = "Log₂ fold change (injured vs. healthy heart)"  # role: log2_fold_change
NEGLOG10P = "-Log₁₀ (p-value)"  # role: neg_log10_pvalue

# Data: replace this block with your own table, for example df = pd.read_csv("differential_expression.csv")
rng = np.random.default_rng(42)
n_genes, n_up, n_down, n_weak = 7500, 260, 190, 500
n_null = n_genes - n_up - n_down - n_weak

# Strongly changed genes: significance grows with the size of the change
strong_fc = 1.0 + rng.gamma(1.8, 0.55, n_up + n_down)
strong_fc *= np.r_[np.ones(n_up), -np.ones(n_down)]
strong_p = np.clip(1.4 + 1.6 * np.abs(strong_fc) + rng.normal(0, 0.8, n_up + n_down), 1.4, None)

# Weakly changed genes: below the fold-change cutoff, some pass the p cutoff
weak_fc = rng.choice([-1, 1], n_weak) * rng.uniform(0.4, 0.98, n_weak)
weak_p = np.clip(0.4 + 1.1 * np.abs(weak_fc) + rng.normal(0, 0.7, n_weak), 0.05, None)

# Unchanged genes: fold changes that trail past the cutoffs, p-values spread evenly from 0 to 1
null_fc = rng.normal(0, 0.5, n_null)
null_p = -np.log10(rng.uniform(0, 1, n_null))

df = pd.DataFrame(
    {
        GENE: [f"ZFH_{i:05d}" for i in rng.permutation(n_genes) + 1],
        LOG2FC: np.r_[strong_fc, weak_fc, null_fc],
        NEGLOG10P: np.r_[strong_p, weak_p, null_p],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
gene_field, x_field, y_field = GENE.translate(ESCAPE), LOG2FC.translate(ESCAPE), NEGLOG10P.translate(ESCAPE)

passes_p = df[NEGLOG10P] >= P_THRESHOLD
df["Status"] = np.select(
    [passes_p & (df[LOG2FC] >= FC_THRESHOLD), passes_p & (df[LOG2FC] <= -FC_THRESHOLD)],
    [UP, DOWN],
    default=NOT_SIGNIFICANT,
)
df["Layer"] = (df["Status"] != NOT_SIGNIFICANT).astype(int)  # colored points draw above the gray mass

x_limit = float(np.ceil(df[LOG2FC].abs().max()))
y_top = float(df[NEGLOG10P].max() * 1.05)

points = (
    alt.Chart(df)
    .mark_circle(size=26)
    .encode(
        x=alt.X(x_field, type="quantitative", title=LOG2FC, scale=alt.Scale(domain=[-x_limit, x_limit], nice=False)),
        y=alt.Y(y_field, type="quantitative", title=NEGLOG10P, scale=alt.Scale(domain=[0, y_top], nice=False)),
        color=alt.Color(
            "Status",
            type="nominal",
            title="Significance",
            scale=alt.Scale(domain=list(STATUS_COLORS), range=list(STATUS_COLORS.values())),
            legend=alt.Legend(symbolOpacity=1, symbolSize=120),
        ),
        opacity=alt.when(alt.datum.Status == NOT_SIGNIFICANT)
        .then(alt.value(GRAY_OPACITY))
        .otherwise(alt.value(COLORED_OPACITY)),
        order=alt.Order("Layer", type="quantitative"),
        tooltip=[
            alt.Tooltip(gene_field, type="nominal", title=GENE),
            alt.Tooltip(x_field, type="quantitative", title="Log₂ fold change", format=".2f"),
            alt.Tooltip(y_field, type="quantitative", title=NEGLOG10P, format=".2f"),
        ],
    )
)

rule_style = {"strokeDash": [6, 4], "strokeWidth": 1.4, "color": INK, "opacity": 0.8}
vlines = alt.Chart(pd.DataFrame({"x": [-FC_THRESHOLD, FC_THRESHOLD]})).mark_rule(**rule_style).encode(x="x:Q")
hline = alt.Chart(pd.DataFrame({"y": [P_THRESHOLD]})).mark_rule(**rule_style).encode(y="y:Q")

chart = (
    (points + vlines + hline)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(
            "Zebrafish Heart Regeneration · volcano-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle"
        ),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        gridColor=INK,
        gridOpacity=0.10,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_legend(
        titleFontSize=11,
        labelFontSize=10,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=8,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK)
)

# Output: PNG at 3200 x 1800 (the fit autosize fills it); pad, never crop, on any shortfall
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TARGET_W, TARGET_H):
    scale = min(1.0, TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
