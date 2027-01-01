"""anyplot.ai
genome-track-multi: Genome Track Viewer
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403


LetsPlot.setup_html()  # noqa: F405

# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
AMBER = "#DDCC77"  # warning / focus anchor outside the categorical pool

# Constants
STRAND_FORWARD = "+"  # the strand value that points right
VARIANT_COLORS = {"SNP": IMPRINT_PALETTE[1], "Indel": IMPRINT_PALETTE[4]}  # Indel red = semantic "bad"
REGULATORY_COLORS = {"Promoter": IMPRINT_PALETTE[3], "Enhancer": IMPRINT_PALETTE[5]}
EXON_COLOR = IMPRINT_PALETTE[2]  # structural blue
COVERAGE_COLOR = IMPRINT_PALETTE[0]  # first categorical series
HIGHLIGHT_WINDOW = 5000  # bp: the variant-densest window of this width is shaded
KB = 1000.0  # positions are drawn in kilobases

# Columns: set these to your table's column names
CHROMOSOME = "Chromosome"  # role: chromosome
START = "Start (bp)"  # role: start
END = "End (bp)"  # role: end
TRACK = "Track"  # role: track
FEATURE_TYPE = "Feature type"  # role: feature_type
VALUE = "Value (depth or quality)"  # role: value
STRAND = "Strand"  # role: strand
LABEL = "Label"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("features.csv")
np.random.seed(42)
region_start, region_end = 27200000, 27280000  # simulated gene cluster (fictional gene ids)
gene_list = [
    ("GTA1", 27204000, 27212000, "+"),
    ("GTA2", 27220000, 27229000, "+"),
    ("GTA3", 27238000, 27248000, "+"),
    ("GTA4", 27252000, 27260000, "-"),
    ("GTA5", 27264000, 27274000, "+"),
]
exon_list = [
    ("GTA1", 27204000, 27205200),
    ("GTA1", 27206500, 27207800),
    ("GTA1", 27210000, 27212000),
    ("GTA2", 27220000, 27221500),
    ("GTA2", 27225000, 27229000),
    ("GTA3", 27238000, 27239500),
    ("GTA3", 27241000, 27242500),
    ("GTA3", 27244000, 27245200),
    ("GTA3", 27246500, 27248000),
    ("GTA4", 27252000, 27253500),
    ("GTA4", 27255000, 27256500),
    ("GTA4", 27258000, 27260000),
    ("GTA5", 27264000, 27265500),
    ("GTA5", 27268000, 27269500),
    ("GTA5", 27271500, 27274000),
]
strand_of = {name: strand for name, _, _, strand in gene_list}
genes = pd.DataFrame(
    {
        TRACK: "genes",
        FEATURE_TYPE: "gene",
        LABEL: [g[0] for g in gene_list],
        START: [g[1] for g in gene_list],
        END: [g[2] for g in gene_list],
        STRAND: [g[3] for g in gene_list],
        VALUE: np.nan,
    }
)
exons = pd.DataFrame(
    {
        TRACK: "genes",
        FEATURE_TYPE: "exon",
        LABEL: [x[0] for x in exon_list],
        START: [x[1] for x in exon_list],
        END: [x[2] for x in exon_list],
        STRAND: [strand_of[x[0]] for x in exon_list],
        VALUE: np.nan,
    }
)

# Coverage: simulated RNA-seq read depth in 200 bp bins, enriched inside exons
bin_starts = np.arange(region_start, region_end, 200)
depth = np.random.exponential(5, len(bin_starts))
for _, _name, exon_start, exon_end in exons[[LABEL, START, END]].itertuples(name=None):
    in_exon = (bin_starts >= exon_start) & (bin_starts <= exon_end)
    depth[in_exon] += np.random.exponential(40, in_exon.sum())
depth = pd.Series(depth).rolling(5, center=True, min_periods=1).mean().to_numpy()  # mean of 5 neighbouring bins
coverage = pd.DataFrame(
    {
        TRACK: "coverage",
        FEATURE_TYPE: "bin",
        LABEL: None,
        START: bin_starts,
        END: bin_starts + 200,
        STRAND: None,
        VALUE: depth,
    }
)

# Variants: SNPs and indels with a quality score
variant_pos = np.sort(np.random.choice(range(region_start + 1000, region_end - 1000), size=18, replace=False))
variants = pd.DataFrame(
    {
        TRACK: "variants",
        FEATURE_TYPE: np.random.choice(["SNP", "SNP", "SNP", "Indel"], size=18),
        LABEL: None,
        START: variant_pos,
        END: variant_pos + 1,
        STRAND: None,
        VALUE: np.random.uniform(20, 99, size=18),
    }
)

# Regulatory elements
regulatory = pd.DataFrame(
    {
        TRACK: "regulatory",
        FEATURE_TYPE: ["Promoter", "Enhancer", "Promoter", "Enhancer", "Promoter", "Enhancer"],
        LABEL: None,
        START: [27201000, 27215000, 27233000, 27249000, 27262000, 27275000],
        END: [27203000, 27218000, 27236000, 27251000, 27263500, 27278000],
        STRAND: None,
        VALUE: np.nan,
    }
)

df = pd.concat([genes, exons, coverage, variants, regulatory], ignore_index=True)
df.insert(0, CHROMOSOME, "chr7")

# Plot: reads only df and the constants above
x_start = df[START].min() / KB
x_end = df[END].max() / KB
span = x_end - x_start
chrom = df[CHROMOSOME].iloc[0]

# Track roles from the table's structure: the genes carry a strand, the coverage is the
# valued track with the most rows, the variants the other valued one, the rest regulatory
track_names = list(df[TRACK].unique())  # top to bottom
has_strand = df.groupby(TRACK, sort=False)[STRAND].apply(lambda s: s.notna().any())
n_valued = df.groupby(TRACK, sort=False)[VALUE].count()
gene_track = has_strand.idxmax()
coverage_track = n_valued.idxmax()
variant_track = n_valued.drop(coverage_track).idxmax()
regulatory_track = next(n for n in track_names if n not in (gene_track, coverage_track, variant_track))

# Track layout: stacked in the order the tracks appear in df, the first one on top
tracks = {}
cursor = 0.0
prev = None
for name in track_names[::-1]:  # bottom to top
    half_h = 0.65 if name == coverage_track else 0.42
    pad_bot = 0.25
    pad_top = 0.55 if name == gene_track else 0.30
    if prev:
        cursor = prev["center"] + prev["half_h"] + prev["pad_top"] + pad_bot + half_h
    prev = {"center": cursor, "half_h": half_h, "pad_top": pad_top}
    tracks[name] = {**prev, "pad_bot": pad_bot}

# Gene track: introns (gene span), exons, names above and strand arrows below
t = tracks[gene_track]
track_rows = df[df[TRACK] == gene_track]
span_len = track_rows[END] - track_rows[START]
is_gene = span_len == span_len.groupby(track_rows[LABEL]).transform("max")  # widest row per label
gene_rows = track_rows[is_gene]
exon_rows = track_rows[~is_gene]
gene_intron_df = pd.DataFrame(
    {"x": gene_rows[START] / KB, "xend": gene_rows[END] / KB, "y": t["center"], "yend": t["center"]}
)
exon_df = pd.DataFrame(
    {
        "xmin": exon_rows[START] / KB,
        "xmax": exon_rows[END] / KB,
        "ymin": t["center"] - t["half_h"],
        "ymax": t["center"] + t["half_h"],
        "gene": exon_rows[LABEL],
        "exon_size": ((exon_rows[END] - exon_rows[START]) / KB).round(1).astype(str) + " kb",
    }
)
gene_mid = (gene_rows[START] + gene_rows[END]) / 2 / KB
gene_label_df = pd.DataFrame({"x": gene_mid, "y": t["center"] + t["half_h"] + 0.28, "label": gene_rows[LABEL]})
strand_df = pd.DataFrame(
    {
        "x": gene_mid,
        "y": t["center"] - t["half_h"] - 0.12,
        "label": np.where(gene_rows[STRAND] == STRAND_FORWARD, "▶", "◀"),
    }
)

# Coverage track: depth scaled into the track, rising from the track's own baseline
t = tracks[coverage_track]
cov_rows = df[df[TRACK] == coverage_track]
cov_plot_df = pd.DataFrame({"x": cov_rows[START] / KB, "depth": cov_rows[VALUE]})
cov_plot_df["ybase"] = t["center"] - t["half_h"]
cov_plot_df["y"] = cov_plot_df["ybase"] + cov_plot_df["depth"] / cov_plot_df["depth"].max() * 2 * t["half_h"]
cov_plot_df["depth_label"] = cov_plot_df["depth"].round(1).astype(str) + "x"
cov_plot_df["pos_label"] = cov_plot_df["x"].round(1).astype(str) + " kb"

# Variant track: lollipop height encodes quality, measured from the track's baseline
t = tracks[variant_track]
var_rows = df[df[TRACK] == variant_track]
max_stem = 2 * t["half_h"]  # a quality of 100 fills the track; stem height is proportional to quality
var_plot_df = pd.DataFrame(
    {
        "x": var_rows[START] / KB,
        "type": var_rows[FEATURE_TYPE],
        "quality": var_rows[VALUE],
        "y_base": t["center"] - t["half_h"],
    }
)
var_plot_df["y_top"] = var_plot_df["y_base"] + var_plot_df["quality"] / 100 * max_stem
var_plot_df["qual_label"] = "QUAL: " + var_plot_df["quality"].round(1).astype(str)
var_plot_df["pos_label"] = var_plot_df["x"].round(1).astype(str) + " kb"

# Regulatory track: one rectangle per element
t = tracks[regulatory_track]
reg_rows = df[df[TRACK] == regulatory_track]
reg_plot_df = pd.DataFrame(
    {
        "xmin": reg_rows[START] / KB,
        "xmax": reg_rows[END] / KB,
        "ymin": t["center"] - t["half_h"],
        "ymax": t["center"] + t["half_h"],
        "element": reg_rows[FEATURE_TYPE],
        "size_label": ((reg_rows[END] - reg_rows[START]) / KB).round(1).astype(str) + " kb",
    }
)

# Track background shading, dividers between neighbouring tracks, and labels left of the data
track_bg = pd.DataFrame(
    [
        {
            "xmin": x_start,
            "xmax": x_end,
            "ymin": tr["center"] - tr["half_h"] - tr["pad_bot"],
            "ymax": tr["center"] + tr["half_h"] + tr["pad_top"],
        }
        for tr in tracks.values()
    ]
)
divider_y = (track_bg["ymax"].to_numpy()[:-1] + track_bg["ymin"].to_numpy()[1:]) / 2
divider_df = pd.DataFrame({"x": x_start, "xend": x_end, "y": divider_y, "yend": divider_y})
label_x = x_start - 0.15 * span
track_labels_df = pd.DataFrame(
    {"x": label_x, "y": [tr["center"] for tr in tracks.values()], "label": [n.capitalize() for n in tracks]}
)
# Short ticks with numbers at the left edge of the two valued tracks
tick_len = 0.008 * span
value_ticks = []
for name, top, unit in ((coverage_track, cov_plot_df["depth"].max(), "x"), (variant_track, 100, "")):
    t = tracks[name]
    for v in np.arange(0, top + 1e-9, 50):
        y = t["center"] - t["half_h"] + v / top * 2 * t["half_h"]
        value_ticks.append({"x": x_start - tick_len, "xend": x_start, "y": y, "label": f"{v:.0f}{unit}"})
value_ticks_df = pd.DataFrame(value_ticks)
# Value-scale notes under the names of the two valued tracks: the range their heights span
scale_notes = {coverage_track: f"0–{cov_plot_df['depth'].max():.0f}x depth", variant_track: "0–100 QUAL"}
scale_notes_df = pd.DataFrame(
    {"x": label_x, "y": [tracks[n]["center"] - 0.32 for n in scale_notes], "label": list(scale_notes.values())}
)

# Highlight: the window of HIGHLIGHT_WINDOW bp that holds the most variants
v_start = var_rows[START].to_numpy()
window_counts = [((v_start >= s) & (v_start < s + HIGHLIGHT_WINDOW)).sum() for s in v_start]
best = int(np.argmax(window_counts))
highlight_df = pd.DataFrame(
    {
        "xmin": [v_start[best] / KB],
        "xmax": [(v_start[best] + HIGHLIGHT_WINDOW) / KB],
        "ymin": [track_bg["ymin"].min()],
        "ymax": [track_bg["ymax"].max()],
    }
)
subtitle = (
    f"Simulated gene cluster — {chrom}:{x_start * KB:,.0f}–{x_end * KB:,.0f}  |  "
    f"Highlight: {window_counts[best]} variants within {HIGHLIGHT_WINDOW / KB:.0f} kb"
)

# Peak coverage annotation at the deepest bin
peak = cov_plot_df.loc[cov_plot_df["depth"].idxmax()]
peak_annotation_df = pd.DataFrame(
    {"x": [peak["x"] + 0.02 * span], "y": [peak["y"]], "label": [f"Peak: {peak['depth']:.0f}x"]}
)

# Highlight colors: amber (theme-independent focus), tinted per theme
highlight_fill = "#FFF8E1" if THEME == "light" else "#2A2000"

tick_positions = list(range(int(x_start), int(x_end) + 1, 20))
tick_labels = [f"{v:,} kb" for v in tick_positions]
variant_colors = {
    k: VARIANT_COLORS.get(k, IMPRINT_PALETTE[(i + 1) % len(IMPRINT_PALETTE)])
    for i, k in enumerate(var_plot_df["type"].unique())
}
regulatory_colors = {
    k: REGULATORY_COLORS.get(k, IMPRINT_PALETTE[(i + 3) % len(IMPRINT_PALETTE)])
    for i, k in enumerate(reg_plot_df["element"].unique())
}

title_str = "genome-track-multi · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    # Highlight region
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=highlight_df,
        fill=highlight_fill,
        color=AMBER,
        size=0.5,
        alpha=0.4,
    )
    # Track background shading
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=track_bg,
        fill=ELEVATED_BG,
        color=INK_MUTED,
        size=0.2,
        alpha=0.5,
    )
    # Divider lines
    + geom_segment(
        aes(x="x", xend="xend", y="y", yend="yend"),
        data=divider_df,
        color=INK_SOFT,
        size=0.3,
        linetype="dashed",
        tooltips="none",
    )
    # Gene track: intron lines
    + geom_segment(
        aes(x="x", xend="xend", y="y", yend="yend"), data=gene_intron_df, color=EXON_COLOR, size=1.0, tooltips="none"
    )
    # Gene track: exon rectangles
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=exon_df,
        fill=EXON_COLOR,
        color=INK,
        size=0.5,
        alpha=0.85,
        tooltips=layer_tooltips().line("Gene: @gene").line("Size: @exon_size"),  # noqa: F405
    )
    # Gene labels (italic, above exons)
    + geom_text(
        aes(x="x", y="y", label="label"), data=gene_label_df, size=4, color=INK, fontface="italic", tooltips="none"
    )
    # Strand direction arrows
    + geom_text(aes(x="x", y="y", label="label"), data=strand_df, size=3.5, color=INK_SOFT, tooltips="none")
    # Coverage: filled area
    + geom_ribbon(
        aes(x="x", ymin="ybase", ymax="y"),
        data=cov_plot_df,
        fill=COVERAGE_COLOR,
        color=COVERAGE_COLOR,
        alpha=0.55,
        size=0.4,
        tooltips=layer_tooltips().line("Position: @pos_label").line("Depth: @depth_label"),  # noqa: F405
    )
    # Coverage peak annotation
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=peak_annotation_df,
        size=3.5,
        color=INK,
        fontface="bold",
        hjust=0,
        tooltips="none",
    )
    # Variant lollipop stems
    + geom_segment(
        aes(x="x", xend="x", y="y_base", yend="y_top", color="type"), data=var_plot_df, size=1.0, tooltips="none"
    )
    # Variant lollipop heads
    + geom_point(
        aes(x="x", y="y_top", color="type"),
        data=var_plot_df,
        size=5,
        stroke=0.8,
        tooltips=layer_tooltips().line("@type").line("@qual_label").line("Position: @pos_label"),  # noqa: F405
    )
    # Regulatory elements
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="element"),
        data=reg_plot_df,
        alpha=0.85,
        size=0.4,
        color=PAGE_BG,
        tooltips=layer_tooltips().line("@element").line("Size: @size_label"),  # noqa: F405
    )
    # Track labels in the left margin, clear of the data
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=track_labels_df,
        size=4.5,
        color=INK,
        fontface="bold",
        hjust=0,
        tooltips="none",
    )
    + geom_text(
        aes(x="x", y="y", label="label"), data=scale_notes_df, size=3.2, color=INK_SOFT, hjust=0, tooltips="none"
    )
    # Value ticks at the left edge of the valued tracks
    + geom_segment(
        aes(x="x", xend="xend", y="y", yend="y"), data=value_ticks_df, color=INK_SOFT, size=0.5, tooltips="none"
    )
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=value_ticks_df,
        size=3,
        color=INK_SOFT,
        hjust=1,
        nudge_x=-0.004 * span,
        tooltips="none",
    )
    # Scales
    + scale_color_manual(values=variant_colors, name="Variant Type\u2003")  # noqa: F405
    + scale_fill_manual(values=regulatory_colors, name="Regulatory\u2003")  # noqa: F405
    + scale_x_continuous(  # noqa: F405
        name=f"Genomic Position ({chrom})", breaks=tick_positions, labels=tick_labels, expand=[0.01, 0.01]
    )
    + scale_y_continuous(expand=[0.04, 0.04])  # noqa: F405
    + labs(title=title_str, subtitle=subtitle)  # noqa: F405
    + coord_cartesian(xlim=[label_x - 0.01 * span, x_end + 0.03 * span])  # noqa: F405
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        plot_title=element_text(size=16, face="bold", color=INK),  # noqa: F405
        plot_subtitle=element_text(size=11, color=INK_SOFT),  # noqa: F405
        axis_title_x=element_text(size=12, color=INK),  # noqa: F405
        axis_title_y=element_blank(),  # noqa: F405
        axis_text_x=element_text(size=10, color=INK_SOFT, angle=0),  # noqa: F405
        axis_text_y=element_blank(),  # noqa: F405
        axis_ticks_y=element_blank(),  # noqa: F405
        panel_grid_major_x=element_line(color=INK_SOFT, size=0.15),  # noqa: F405
        panel_grid_major_y=element_blank(),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        legend_title=element_text(size=10, face="bold", color=INK, margin=[0, 12, 0, 0]),  # noqa: F405
        legend_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
        legend_position="bottom",
        legend_box="horizontal",
        legend_direction="horizontal",
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        plot_margin=[10, 10, 5, 10],
    )
    + ggsize(800, 450)  # noqa: F405
)

# Save — scale=4 → 3200×1800 px
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)  # noqa: F405
ggsave(plot, f"plot-{THEME}.html", path=".")  # noqa: F405
