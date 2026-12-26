"""anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-19
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import pdist


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint diverging colormap: red - theme-adaptive midpoint - blue
IMPRINT_DIV = ["#AE3030", PAGE_BG, "#4467A3"]
# Family strip: Imprint colors without the blue and the red of the diverging scale
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FAMILY_COLORS = [color for color in IMPRINT if color not in ("#4467A3", "#AE3030")]

# Columns: set these to your table's names
STYLE = "Music style"  # role: y
PROPERTY = "Property of sound"  # role: x
LEVEL = "Level (z-score per property)"  # role: value
FAMILY = "Family"  # role: row_group

# Data: replace this block with your own long table, one row per cell, for example df = pd.read_csv("styles.csv")
# Invented levels of 14 sound properties for 24 music styles in five families; each style is its
# family's profile plus a personal spread (a few fit no family), standardized per property
properties = [
    "Tempo",
    "Loudness",
    "Distortion",
    "Vocals",
    "Improvisation",
    "Syncopation",
    "Acoustic",
    "Synth",
    "Bass weight",
    "Harmony",
    "Repetition",
    "Percussion",
    "Lyrics",
    "Swing",
]
profiles = {
    "Rock": [0.8, 1.5, 1.6, 1.0, -0.2, -0.3, -0.5, -1.2, 0.2, -0.5, 0.3, 0.6, 0.8, -1.0],
    "Electronic": [1.2, 0.8, 0.2, -1.5, -0.8, 0.3, -1.6, 1.8, 1.4, -0.3, 1.6, 1.0, -1.5, -0.8],
    "Jazz": [0.2, -0.5, -1.2, -0.4, 1.8, 1.2, 1.0, -1.0, -0.2, 1.8, -1.4, 0.2, -0.6, 1.6],
    "Folk": [-0.4, -1.3, -1.3, 1.0, 0.1, -0.6, 1.8, -1.4, -1.2, 0.2, 0.0, -1.1, 1.5, -0.2],
    "Soul and hip-hop": [-0.1, 0.3, -0.5, 1.0, -0.3, 1.5, -0.2, 0.5, 1.3, 0.6, 0.8, 1.2, 1.1, 0.4],
}
styles = [  # (style, family, spread around the family profile)
    ("Punk", "Rock", 0.45),
    ("Classic rock", "Rock", 0.5),
    ("Metal", "Rock", 0.6),
    ("Grunge", "Rock", 0.45),
    ("Indie rock", "Rock", 0.7),
    ("Techno", "Electronic", 0.45),
    ("House", "Electronic", 0.5),
    ("Ambient", "Electronic", 1.2),
    ("Drum and bass", "Electronic", 0.55),
    ("Synthwave", "Electronic", 0.7),
    ("Bebop", "Jazz", 0.5),
    ("Cool jazz", "Jazz", 0.5),
    ("Swing", "Jazz", 0.55),
    ("Free jazz", "Jazz", 1.2),
    ("Bluegrass", "Folk", 0.55),
    ("Celtic folk", "Folk", 0.5),
    ("Country", "Folk", 0.6),
    ("Singer-songwriter", "Folk", 0.5),
    ("Flamenco", "Folk", 1.1),
    ("Motown", "Soul and hip-hop", 0.45),
    ("Funk", "Soul and hip-hop", 0.6),
    ("Trap", "Soul and hip-hop", 0.5),
    ("Boom bap", "Soul and hip-hop", 0.45),
    ("Neo-soul", "Soul and hip-hop", 0.7),
]
rng = np.random.default_rng(11)
raw = np.array([np.array(profiles[family]) + rng.normal(0, spread, len(properties)) for _, family, spread in styles])
z = (raw - raw.mean(axis=0)) / raw.std(axis=0)
df = (
    pd.DataFrame(z, index=[name for name, _, _ in styles], columns=properties)
    .rename_axis(index=STYLE, columns=PROPERTY)
    .stack()
    .rename(LEVEL)
    .reset_index()
)
df[FAMILY] = df[STYLE].map({name: family for name, family, _ in styles})

# Plot: reads only df and the constants above
# One row per cell becomes the matrix again, in the data's row and column order
table = df.pivot_table(index=STYLE, columns=PROPERTY, values=LEVEL, sort=False, dropna=False)
n_rows, n_cols = table.shape
families = list(dict.fromkeys(df[FAMILY]))
family_of = df.drop_duplicates(STYLE)[[STYLE, FAMILY]]

# Hierarchical clustering (Ward linkage, Euclidean distance) on rows and columns; a missing cell is
# imputed with its row mean for the ordering only and stays uncolored in the heatmap
filled = table.apply(lambda row: row.fillna(row.mean()), axis=1).fillna(0.0).to_numpy()
row_dendro = dendrogram(linkage(pdist(filled), method="ward"), no_plot=True)
col_dendro = dendrogram(linkage(pdist(filled.T), method="ward"), no_plot=True)
row_order = list(table.index[row_dendro["leaves"]])
col_order = list(table.columns[col_dendro["leaves"]])

# Dendrogram links as segments: leaf k sits at position k, the merge height on the other axis
row_seg, col_seg = (
    pd.DataFrame(
        [
            {"p1": (c[k] - 5) / 10, "h1": d[k], "p2": (c[k + 1] - 5) / 10, "h2": d[k + 1]}
            for c, d in zip(tree["icoord"], tree["dcoord"], strict=True)
            for k in range(3)
        ]
    )
    for tree in (row_dendro, col_dendro)
)

ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
style_f, prop_f, level_f, family_f = (name.translate(ESCAPE) for name in (STYLE, PROPERTY, LEVEL, FAMILY))

# Layout in view pixels (square canvas, scale_factor 4)
DENDRO, STRIP = 62, 12
COL_TREE = 100  # the column tree's view is as tall as the family legend beside it
HEAT_W, HEAT_H = 336, 288

row_top = row_seg[["h1", "h2"]].to_numpy().max()
col_top = col_seg[["h1", "h2"]].to_numpy().max()

# Equally strong on both sides of zero: the color domain is symmetric around 0, seven ticks, whole numbers for a limit of 3
limit = float(np.ceil(df[LEVEL].abs().max()))
ticks = [float(v) for v in np.linspace(-limit, limit, 7)]

row_dendro_chart = (
    alt.Chart(row_seg)
    .mark_rule(strokeWidth=0.8, color=INK_SOFT)
    .encode(
        x=alt.X("h1:Q", axis=None, scale=alt.Scale(domain=[row_top, 0])),
        x2="h2:Q",
        y=alt.Y("p1:Q", axis=None, scale=alt.Scale(domain=[n_rows - 0.5, -0.5])),
        y2="p2:Q",
    )
    .properties(width=DENDRO, height=HEAT_H)
)

# Each column leaf sits at the center of its cells: leaf k at k on a domain from -0.5 to n - 0.5
col_dendro_chart = (
    alt.Chart(col_seg)
    .mark_rule(strokeWidth=0.8, color=INK_SOFT)
    .encode(
        x=alt.X("p1:Q", axis=None, scale=alt.Scale(domain=[-0.5, n_cols - 0.5])),
        x2="p2:Q",
        y=alt.Y("h1:Q", axis=None, scale=alt.Scale(domain=[0, col_top])),
        y2="h2:Q",
    )
    .properties(width=HEAT_W, height=COL_TREE)
)

family_scale = alt.Scale(domain=families, range=FAMILY_COLORS)

# The family strip touches the row tree and the matrix, one cell per row
strip = (
    alt.Chart(family_of.assign(strip=""))
    .mark_rect()
    .encode(
        x=alt.X("strip:N", axis=None),
        y=alt.Y(style_f, type="ordinal", sort=row_order, axis=None),
        color=alt.Color(family_f, type="nominal", scale=family_scale, legend=None),
        tooltip=[alt.Tooltip(style_f, title=STYLE), alt.Tooltip(family_f, title=FAMILY)],
    )
    .properties(width=STRIP, height=HEAT_H)
)

heatmap = (
    alt.Chart(df)
    .mark_rect()
    .encode(
        x=alt.X(
            prop_f,
            type="ordinal",
            sort=col_order,
            title=PROPERTY,
            axis=alt.Axis(labelFontSize=10, titleFontSize=12, labelAngle=270, labelColor=INK_SOFT, titleColor=INK),
        ),
        y=alt.Y(
            style_f,
            type="ordinal",
            sort=row_order,
            title=STYLE,
            axis=alt.Axis(labelFontSize=10, titleFontSize=12, labelColor=INK_SOFT, titleColor=INK, orient="right"),
        ),
        color=alt.Color(
            level_f,
            type="quantitative",
            title=LEVEL,
            scale=alt.Scale(domain=[-limit, limit], range=IMPRINT_DIV, domainMid=0, interpolate="rgb"),
            legend=alt.Legend(
                orient="bottom",
                direction="horizontal",
                values=ticks,
                titleFontSize=11,
                labelFontSize=10,
                gradientLength=HEAT_W - 40,
                gradientThickness=11,
                titleLimit=240,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                labelColor=INK_SOFT,
                titleColor=INK,
                padding=6,
            ),
        ),
        tooltip=[
            alt.Tooltip(style_f, title=STYLE),
            alt.Tooltip(prop_f, title=PROPERTY),
            alt.Tooltip(level_f, title=LEVEL, format=".2f"),
        ],
    )
    .properties(width=HEAT_W, height=HEAT_H)
    .interactive()
)

# Legend carrier beside the column tree: a view with no marks that draws the family legend
family_legend = (
    alt.Chart(pd.DataFrame({FAMILY: families}))
    .mark_square(filled=True, size=0)
    .encode(
        color=alt.Color(
            family_f,
            type="nominal",
            title=FAMILY,
            scale=family_scale,
            legend=alt.Legend(
                orient="left",
                symbolType="square",
                symbolSize=90,
                symbolOpacity=1,
                titleFontSize=11,
                labelFontSize=10,
                labelColor=INK_SOFT,
                titleColor=INK,
                padding=4,
                offset=6,
            ),
        )
    )
    .properties(width=1, height=COL_TREE)
)

# The empty corner keeps the column tree over the cells; the style labels sit on the right,
# so no axis widens the heatmap view on its left
corner = (
    alt.Chart(pd.DataFrame({"x": [0]}))
    .mark_point(opacity=0)
    .encode(x=alt.X("x:Q", axis=None), y=alt.Y("x:Q", axis=None))
    .properties(width=DENDRO + STRIP, height=COL_TREE)
)

top = alt.hconcat(corner, col_dendro_chart, family_legend, spacing=0).resolve_scale(color="independent")
bottom = alt.hconcat(row_dendro_chart, strip, heatmap, spacing=0).resolve_scale(color="independent")
chart = (
    alt.vconcat(top, bottom)
    .resolve_scale(color="independent")
    .properties(
        title=alt.Title("heatmap-clustered · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
        background=PAGE_BG,
        spacing=0,
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save outputs
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) to the square target canvas
TW, TH = 2400, 2400
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    # A compound chart lands here: scale an overshoot down as a whole, then centre it on the page color
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
