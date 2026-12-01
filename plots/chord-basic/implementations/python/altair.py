"""anyplot.ai
chord-basic: Basic Chord Diagram
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "From"  # role: source
TARGET = "To"  # role: target
VALUE = "Flow (thousand people)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
df = pd.DataFrame(
    [
        ("Europe", "North America", 45),
        ("North America", "Europe", 30),
        ("Europe", "Asia", 25),
        ("Asia", "Europe", 35),
        ("Asia", "North America", 40),
        ("North America", "Asia", 20),
        ("Africa", "Europe", 55),
        ("Europe", "Africa", 15),
        ("Africa", "North America", 25),
        ("South America", "North America", 50),
        ("North America", "South America", 18),
        ("South America", "Europe", 22),
        ("Oceania", "Asia", 30),
        ("Asia", "Oceania", 25),
        ("Oceania", "Europe", 12),
    ],
    columns=[SOURCE, TARGET, VALUE],
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
ENTITY = "Entity"
X, Y, ORDER, CHORD = "x", "y", "order", "chord"

# Entities in order of first appearance; one palette color each
entities = list(dict.fromkeys(pd.concat([df[SOURCE], df[TARGET]])))
color_scale = alt.Scale(domain=entities, range=IMPRINT_PALETTE)

# Layout units: circle of radius R_OUTER centred in a square domain with room for the labels
R_OUTER, R_INNER, R_CHORD = 480, 450, 438
R_LABEL = R_OUTER + 24
LIM = 780
VIEW_ASPECT = 0.905  # view height / width once the title takes its share of the square canvas
center = np.zeros(2)

# Arc length of each entity grows with its total flow (outgoing + incoming)
totals = df.groupby(SOURCE)[VALUE].sum().add(df.groupby(TARGET)[VALUE].sum(), fill_value=0).reindex(entities)
gap = 0.05
arc_len = totals / totals.sum() * (2 * np.pi - gap * len(entities))
arc_start = -np.pi / 2 + arc_len.cumsum().shift(fill_value=0) + gap * np.arange(len(entities))
out_share = df.groupby(SOURCE)[VALUE].sum().reindex(entities).fillna(0) / totals

# Outer arc ring polygons
arcs_rows = []
for e in entities:
    angles = np.linspace(arc_start[e], arc_start[e] + arc_len[e], 50)
    xs = np.concatenate([R_OUTER * np.cos(angles), R_INNER * np.cos(angles[::-1])])
    ys = np.concatenate([R_OUTER * np.sin(angles), R_INNER * np.sin(angles[::-1])])
    arcs_rows += [{ENTITY: e, X: x, Y: y, ORDER: i} for i, (x, y) in enumerate(zip(xs, ys, strict=True))]
arcs_df = pd.DataFrame(arcs_rows)

# Each arc holds its outgoing chords first, then its incoming ones, each as wide as its flow
src_pos = arc_start.copy()
tgt_pos = arc_start + out_share * arc_len
t = np.linspace(0, 1, 35)
b1, b2, b3 = (1 - t) ** 2, 2 * (1 - t) * t, t**2


def point(angle):
    return np.array([R_CHORD * np.cos(angle), R_CHORD * np.sin(angle)])


chords_rows = []
for _, row in df.iterrows():
    src, tgt, val = row[SOURCE], row[TARGET], row[VALUE]
    sw = val / totals[src] * arc_len[src]
    tw = val / totals[tgt] * arc_len[tgt]
    sa, ta = src_pos[src], tgt_pos[tgt]
    src_pos[src] += sw
    tgt_pos[tgt] += tw
    arc_s = np.array([point(a) for a in np.linspace(sa, sa + sw, 10)])
    arc_t = np.array([point(a) for a in np.linspace(ta, ta + tw, 10)])
    bez_1 = np.outer(b1, point(sa + sw)) + np.outer(b2, center) + np.outer(b3, point(ta))
    bez_2 = np.outer(b1, point(ta + tw)) + np.outer(b2, center) + np.outer(b3, point(sa))
    pts = np.vstack([arc_s, bez_1, arc_t, bez_2])
    chords_rows += [
        {SOURCE: src, TARGET: tgt, VALUE: val, CHORD: f"{src}->{tgt}", X: px, Y: py, ORDER: i}
        for i, (px, py) in enumerate(pts)
    ]
chords_df = pd.DataFrame(chords_rows)

# Entity labels outside the ring, aligned away from the circle
mid = arc_start + arc_len / 2
labels_df = pd.DataFrame(
    {
        ENTITY: entities,
        X: R_LABEL * np.cos(mid.values),
        Y: R_LABEL * np.sin(mid.values),
        "left": np.cos(mid.values) >= 0,
    }
)

x_enc = alt.X(f"{X}:Q", scale=alt.Scale(domain=[-LIM, LIM]), axis=None)
y_enc = alt.Y(f"{Y}:Q", scale=alt.Scale(domain=[LIM * VIEW_ASPECT, -LIM * VIEW_ASPECT]), axis=None)
entity_color = alt.Color(f"{ENTITY}:N", scale=color_scale, legend=None)

arcs_layer = (
    alt.Chart(arcs_df)
    .mark_line(filled=True, strokeWidth=0)
    .encode(x=x_enc, y=y_enc, color=entity_color, detail=f"{ENTITY}:N", order=f"{ORDER}:Q")
)

# Hovering a chord highlights it; the tooltip shows its exact flow
hover = alt.selection_point(fields=[CHORD], on="pointerover", empty="all")
chords_layer = (
    alt.Chart(chords_df)
    .mark_line(filled=True, strokeWidth=0)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(SOURCE.translate(ESCAPE), type="nominal", scale=color_scale, legend=None),
        detail=f"{CHORD}:N",
        order=f"{ORDER}:Q",
        opacity=alt.condition(hover, alt.value(0.8), alt.value(0.55)),
        tooltip=[
            alt.Tooltip(SOURCE.translate(ESCAPE), type="nominal", title=SOURCE),
            alt.Tooltip(TARGET.translate(ESCAPE), type="nominal", title=TARGET),
            alt.Tooltip(VALUE.translate(ESCAPE), type="quantitative", title=VALUE),
        ],
    )
    .add_params(hover)
)

label_layers = [
    alt.Chart(labels_df[labels_df["left"] == is_left])
    .mark_text(fontSize=19, fontWeight="bold", align="left" if is_left else "right")
    .encode(x=x_enc, y=y_enc, text=f"{ENTITY}:N", color=entity_color)
    for is_left in (True, False)
]

chart = (
    alt.layer(chords_layer, arcs_layer, *label_layers)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text="chord-basic · python · altair · anyplot.ai",
            subtitle=f"Migration between continents, in {VALUE.split('(')[1].rstrip(')')}",
            fontSize=22,
            subtitleFontSize=15,
            color=INK,
            subtitleColor=INK_SOFT,
            anchor="middle",
            offset=12,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
)

# Save: PNG at scale 4 (2400 x 2400), then pad-only to the exact target. Never crop.
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
