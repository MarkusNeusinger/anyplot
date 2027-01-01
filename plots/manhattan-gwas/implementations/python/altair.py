""" anyplot.ai
manhattan-gwas: Manhattan Plot for GWAS
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GENOME_WIDE_P = 5e-8  # conventional genome-wide significance threshold
SUGGESTIVE_P = 1e-5  # conventional suggestive threshold

# Columns: set these to your table's column names
CHROMOSOME = "Chromosome"  # role: chromosome
POSITION = "Position (bp)"  # role: position
P_VALUE = "P-value"  # role: p_value

# Data: replace this block with your own table, for example df = pd.read_csv("gwas.csv")
np.random.seed(42)
chrom_lengths_mb = {
    "1": 249,
    "2": 243,
    "3": 198,
    "4": 191,
    "5": 182,
    "6": 171,
    "7": 159,
    "8": 145,
    "9": 138,
    "10": 134,
    "11": 135,
    "12": 133,
    "13": 114,
    "14": 107,
    "15": 102,
    "16": 90,
    "17": 83,
    "18": 80,
    "19": 59,
    "20": 64,
    "21": 47,
    "22": 51,
}
loci_peak = {"2": 9.4, "6": 10.0, "8": 8.6, "15": 9.8, "3": 5.9, "11": 5.8, "19": 6.0}  # lead -log10 p per locus
locus_width_bp = 1_500_000
n_neighbors = 150
frames = []
for chrom, length in chrom_lengths_mb.items():
    n_snps = length * 20  # ~20 SNPs per Mb
    positions = np.random.randint(1, length * 1_000_000, n_snps)
    pvalues = np.random.uniform(1e-12, 1.0, n_snps)  # unassociated variants: uniform p
    if chrom in loci_peak:
        # lead variant plus neighbors whose height falls with distance, so the column has no gap
        lead = np.random.randint(locus_width_bp, length * 1_000_000 - locus_width_bp)
        frac = (np.arange(n_neighbors) + np.random.uniform(0, 1, n_neighbors)) / n_neighbors
        distance = locus_width_bp * (1 - frac) * np.random.uniform(0.7, 1.0, n_neighbors)
        side = np.random.choice([-1, 1], n_neighbors)
        positions = np.concatenate([positions, [lead], (lead + side * distance).astype(int)])
        pvalues = np.concatenate([pvalues, [10 ** -loci_peak[chrom]], 10 ** -(loci_peak[chrom] * frac)])
    order = np.argsort(positions)
    frames.append(pd.DataFrame({CHROMOSOME: chrom, POSITION: positions[order], P_VALUE: pvalues[order]}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
NEG_LOG_P = "-log₁₀(p-value)"
CUMULATIVE = "Genomic position"
SHADE = "Chromosome shade"
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Lay the chromosomes end to end, in the order they appear in the data
spans = df.groupby(CHROMOSOME, sort=False)[POSITION].max()
offsets = spans.cumsum() - spans
plot_df = df.copy()
plot_df[CUMULATIVE] = df[POSITION] + df[CHROMOSOME].map(offsets)
plot_df[NEG_LOG_P] = -np.log10(df[P_VALUE])
plot_df[SHADE] = df[CHROMOSOME].map({c: str(i % 2) for i, c in enumerate(spans.index)})
centers = (offsets + spans / 2).round().astype(int)
label_expr = "{" + ", ".join(f"'{c}': '{name}'" for name, c in centers.items()) + "}[datum.value]"
total = int(spans.sum())

gw_line = -np.log10(GENOME_WIDE_P)
sug_line = -np.log10(SUGGESTIVE_P)

points = (
    alt.Chart(plot_df)
    .mark_circle()
    .encode(
        x=alt.X(
            CUMULATIVE.translate(ESCAPE),
            type="quantitative",
            title=CHROMOSOME,
            scale=alt.Scale(domain=[0, total], nice=False),
            axis=alt.Axis(values=centers.tolist(), labelExpr=label_expr, ticks=False, grid=False, labelPadding=6),
        ),
        y=alt.Y(
            NEG_LOG_P.translate(ESCAPE),
            type="quantitative",
            title=NEG_LOG_P,
            scale=alt.Scale(domain=[0, plot_df[NEG_LOG_P].max() * 1.05], nice=False),
            axis=alt.Axis(tickMinStep=1),
        ),
        color=alt.Color(
            SHADE.translate(ESCAPE),
            type="nominal",
            legend=None,
            scale=alt.Scale(domain=["0", "1"], range=[IMPRINT_PALETTE[0], IMPRINT_PALETTE[2]]),
        ),
        size=alt.condition(alt.datum[NEG_LOG_P] > gw_line, alt.value(34), alt.value(9)),
        opacity=alt.condition(alt.datum[NEG_LOG_P] > gw_line, alt.value(1.0), alt.value(0.65)),
        order=alt.Order(NEG_LOG_P.translate(ESCAPE), type="quantitative"),
        tooltip=[
            alt.Tooltip(CHROMOSOME.translate(ESCAPE), type="nominal", title=CHROMOSOME),
            alt.Tooltip(POSITION.translate(ESCAPE), type="quantitative", title=POSITION, format=","),
            alt.Tooltip(P_VALUE.translate(ESCAPE), type="quantitative", title=P_VALUE, format=".2e"),
        ],
    )
)

threshold_rules = [
    alt.Chart(pd.DataFrame({NEG_LOG_P: [value]}))
    .mark_rule(strokeDash=dash, color=INK_MUTED, size=width)
    .encode(y=alt.Y(NEG_LOG_P.translate(ESCAPE), type="quantitative"))
    for value, dash, width in [(gw_line, [8, 4], 1.5), (sug_line, [2, 3], 1.2)]
]

chart = (
    alt.layer(points, *threshold_rules)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("manhattan-gwas · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
