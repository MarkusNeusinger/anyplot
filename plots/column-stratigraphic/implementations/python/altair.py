""" anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Position 5 (matte red) is the semantic anchor for unconformities (lost time in the record),
# so the lithologies take every other position in order.
UNCONFORMITY = IMPRINT_PALETTE[4]
LITHOLOGY_COLORS = [c for i, c in enumerate(IMPRINT_PALETTE) if i != 4]

# Constants
# Texture per rock type after the FGDC/USGS conventions; unknown rock types fall back to stipple.
BRICK = "brick"
PATTERNS = {"Sandstone": "·", "Shale": "—", "Siltstone": "╌", "Conglomerate": "◯", "Limestone": BRICK}
PATTERN_DEFAULT = "·"

# Columns: set these to your table's column names
TOP = "Top (m)"  # role: top
BOTTOM = "Bottom (m)"  # role: bottom
LITHOLOGY = "Lithology"  # role: lithology
FORMATION = "Formation"  # role: formation
AGE = "Age"  # role: age
GAP_BELOW = "Unconformity below"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("section.csv")
# Synthetic sedimentary section with invented formations, Permian (top) to Cambrian (bottom), 10 layers, 5 rock types
df = pd.DataFrame(
    {
        TOP: [0, 15, 30, 60, 80, 115, 150, 165, 178, 192],
        BOTTOM: [15, 30, 60, 80, 115, 150, 165, 178, 192, 200],
        LITHOLOGY: [
            "Limestone",
            "Siltstone",
            "Sandstone",
            "Shale",
            "Siltstone",
            "Limestone",
            "Limestone",
            "Shale",
            "Sandstone",
            "Conglomerate",
        ],
        FORMATION: [
            "Chalkline Fm",
            "Pepperwood Fm",
            "Dunecrest Sandstone",
            "Hollyhock Fm",
            "Steppingstone Group",
            "Roseface Limestone",
            "Milkvein Limestone",
            "Brindle Shale",
            "Tinsmith Sandstone",
            "Tinsmith Basal Conglomerate",
        ],
        AGE: ["Permian"] * 4 + ["Pennsylvanian", "Mississippian"] + ["Cambrian"] * 4,
        GAP_BELOW: [False, False, False, False, True, True, False, False, False, False],
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
TOP_F, BOTTOM_F = TOP.translate(ESCAPE), BOTTOM.translate(ESCAPE)
LITHOLOGY_F, FORMATION_F, AGE_F = LITHOLOGY.translate(ESCAPE), FORMATION.translate(ESCAPE), AGE.translate(ESCAPE)

# Horizontal layout in x units (the column has no data on x): age lane | column | formation lane | thickness | gaps
COL_L, COL_R = 4.4, 12.0
X_AGE, X_BRACKET = 0.9, 0.35
X_FORMATION, X_THICKNESS, X_GAP_LEAD, X_GAP_LABEL = COL_R + 0.4, 20.6, 20.9, 21.0
X_SCALE = alt.Scale(domain=[0, 25])
Y_SCALE = alt.Scale(domain=[df[TOP].min(), df[BOTTOM].max()], reverse=True)

layers = df.assign(thick=df[BOTTOM] - df[TOP], mid=(df[TOP] + df[BOTTOM]) / 2, x0=COL_L, x1=COL_R)
layers["thick_label"] = layers["thick"].map(lambda v: f"{v:g} m")
lithology_order = list(dict.fromkeys(df[LITHOLOGY]))
pattern_of = {name: PATTERNS.get(name, PATTERN_DEFAULT) for name in lithology_order}

# Glyph texture: rows of one glyph tiled across the column, one row only in thin layers,
# glyph size following the layer's thickness so no glyph crosses a boundary.
col_x = np.arange(COL_L + 0.45, COL_R - 0.2, 0.75)
glyph_rows, brick_rows = [], []
SPAN = df[BOTTOM].max() - df[TOP].min()  # all depth steps scale with the section
BRICK_H, BRICK_W = SPAN / 40, 1.5
for _, row in layers.iterrows():
    kind = pattern_of[row[LITHOLOGY]]
    info = {
        "formation": row[FORMATION],
        "lithology": row[LITHOLOGY],
        "age": row[AGE],
        "top": row[TOP],
        "bottom": row[BOTTOM],
        "thick": row["thick"],
    }
    if kind == BRICK:
        # staggered brick courses, clipped to the layer and to the column
        for k, y_top in enumerate(np.arange(row[TOP], row[BOTTOM], BRICK_H)):
            y_bot = min(y_top + BRICK_H, row[BOTTOM])
            start = COL_L - (BRICK_W / 2 if k % 2 else 0.0)
            for x_left in np.arange(start, COL_R, BRICK_W):
                brick_rows.append(
                    {"y0": y_top, "y1": y_bot, "bx0": max(x_left, COL_L), "bx1": min(x_left + BRICK_W, COL_R), **info}
                )
        continue
    n_rows = max(1, int(row["thick"] // (SPAN / 25)))
    size = float(np.clip(row["thick"] / SPAN * 160, 8, 13))
    for i in range(n_rows):
        for x_pos in col_x:
            glyph_rows.append(
                {"depth": row[TOP] + row["thick"] * (i + 0.5) / n_rows, "x": x_pos, "glyph": kind, "size": size, **info}
            )
glyphs = pd.DataFrame(glyph_rows)
bricks = pd.DataFrame(brick_rows)

# One bracket per run of the same period, ticks at its top and bottom
runs = (df[AGE] != df[AGE].shift()).cumsum()
periods = df.groupby(runs, sort=False).agg(age=(AGE, "first"), top=(TOP, "min"), bottom=(BOTTOM, "max"))
periods["mid"] = (periods["top"] + periods["bottom"]) / 2
period_ticks = pd.DataFrame(
    {"depth": pd.concat([periods["top"], periods["bottom"]]).unique(), "xa": X_BRACKET, "xb": 0.7}
)

# Unconformities: wavy line across the column, plus a leader to a label right of the thickness lane
gap_depths = df.loc[df[GAP_BELOW], BOTTOM].tolist()
wave_x = np.linspace(COL_L, COL_R, 240)
waves = pd.DataFrame(
    [
        {"gap": d, "x": x, "depth": d + SPAN * 0.008 * np.sin(2 * np.pi * (x - COL_L) / 0.9)}
        for d in gap_depths
        for x in wave_x
    ]
)
gaps = pd.DataFrame({"depth": gap_depths, "xa": X_GAP_LEAD - 0.4, "xb": X_GAP_LEAD + 0.0, "label": "Unconformity"})

y_axis = alt.Axis(
    labelFontSize=12,
    titleFontSize=14,
    tickCount=10,
    grid=False,
    domainColor=INK_SOFT,
    domainWidth=1.2,
    tickColor=INK_SOFT,
    labelColor=INK_SOFT,
    titleColor=INK,
)

# The same six tooltip lines on every mark inside a layer, so hover works anywhere on it
hover = [
    alt.Tooltip("formation:N", title=FORMATION),
    alt.Tooltip("lithology:N", title=LITHOLOGY),
    alt.Tooltip("age:N", title=AGE),
    alt.Tooltip("top:Q", title=TOP),
    alt.Tooltip("bottom:Q", title=BOTTOM),
    alt.Tooltip("thick:Q", title="Thickness (m)"),
]

rects = (
    alt.Chart(layers)
    .mark_rect(stroke=INK, strokeWidth=1.4)
    .encode(
        y=alt.Y(TOP_F, type="quantitative", title="Depth (m)", scale=Y_SCALE, axis=y_axis),
        y2=alt.Y2(BOTTOM_F),
        x=alt.X("x0:Q", scale=X_SCALE, axis=None),
        x2="x1:Q",
        color=alt.Color(
            LITHOLOGY_F,
            type="nominal",
            title=LITHOLOGY,
            sort=None,
            scale=alt.Scale(domain=lithology_order, range=LITHOLOGY_COLORS),
            legend=alt.Legend(
                titleFontSize=13,
                labelFontSize=12,
                symbolSize=320,
                orient="bottom",
                direction="horizontal",
                titlePadding=8,
                symbolStrokeWidth=1.0,
                symbolStrokeColor=INK_SOFT,
                padding=8,
            ),
        ),
        tooltip=[
            alt.Tooltip(FORMATION_F, title=FORMATION),
            alt.Tooltip(LITHOLOGY_F, title=LITHOLOGY),
            alt.Tooltip(AGE_F, title=AGE),
            alt.Tooltip(TOP_F, title=TOP),
            alt.Tooltip(BOTTOM_F, title=BOTTOM),
            alt.Tooltip("thick:Q", title="Thickness (m)"),
        ],
    )
)

glyph_layer = (
    alt.Chart(glyphs)
    .mark_text(color="#1A1A17", opacity=0.68, fontWeight="bold")
    .encode(
        y=alt.Y("depth:Q", scale=Y_SCALE),
        x=alt.X("x:Q", scale=X_SCALE),
        text="glyph:N",
        size=alt.Size("size:Q", scale=None, legend=None),
        tooltip=hover,
    )
)

brick_layer = (
    alt.Chart(bricks)
    .mark_rect(fillOpacity=0, stroke="#1A1A17", strokeOpacity=0.6, strokeWidth=1.2)
    .encode(y=alt.Y("y0:Q", scale=Y_SCALE), y2="y1:Q", x=alt.X("bx0:Q", scale=X_SCALE), x2="bx1:Q", tooltip=hover)
)

formation_labels = (
    alt.Chart(layers)
    .mark_text(fontSize=13, fontWeight="bold", align="left", color=INK, x=alt.ExprRef(f"scale('x', {X_FORMATION})"))
    .encode(y=alt.Y("mid:Q", scale=Y_SCALE), text=alt.Text(FORMATION_F, type="nominal"))
)

thickness_labels = (
    alt.Chart(layers)
    .mark_text(
        fontSize=12, align="right", color=INK_MUTED, fontStyle="italic", x=alt.ExprRef(f"scale('x', {X_THICKNESS})")
    )
    .encode(y=alt.Y("mid:Q", scale=Y_SCALE), text="thick_label:N")
)

bracket = (
    alt.Chart(periods)
    .mark_rule(strokeWidth=2.0, color=INK_SOFT, x=alt.ExprRef(f"scale('x', {X_BRACKET})"))
    .encode(y=alt.Y("top:Q", scale=Y_SCALE), y2="bottom:Q")
)

bracket_ticks = (
    alt.Chart(period_ticks)
    .mark_rule(strokeWidth=2.0, color=INK_SOFT)
    .encode(y=alt.Y("depth:Q", scale=Y_SCALE), x=alt.X("xa:Q", scale=X_SCALE), x2="xb:Q")
)

period_labels = (
    alt.Chart(periods)
    .mark_text(
        fontSize=11,
        fontStyle="italic",
        fontWeight="bold",
        align="left",
        color=INK,
        x=alt.ExprRef(f"scale('x', {X_AGE})"),
    )
    .encode(y=alt.Y("mid:Q", scale=Y_SCALE), text="age:N")
)

# Wavy unconformity: a page-colored halo under the red line keeps it visible on every fill
wave_halo = (
    alt.Chart(waves)
    .mark_line(strokeWidth=7, color=PAGE_BG, strokeJoin="round")
    .encode(x=alt.X("x:Q", scale=X_SCALE), y=alt.Y("depth:Q", scale=Y_SCALE), detail="gap:N")
)
wave_line = (
    alt.Chart(waves)
    .mark_line(strokeWidth=3.5, color=UNCONFORMITY, strokeJoin="round")
    .encode(x=alt.X("x:Q", scale=X_SCALE), y=alt.Y("depth:Q", scale=Y_SCALE), detail="gap:N")
)

gap_leader = (
    alt.Chart(gaps)
    .mark_rule(strokeWidth=2.0, color=UNCONFORMITY, strokeDash=[4, 3])
    .encode(y=alt.Y("depth:Q", scale=Y_SCALE), x=alt.X("xa:Q", scale=X_SCALE), x2="xb:Q")
)

gap_labels = (
    alt.Chart(gaps)
    .mark_text(fontSize=13, color=UNCONFORMITY, fontWeight="bold", align="left", dx=4)
    .encode(y=alt.Y("depth:Q", scale=Y_SCALE), x=alt.X("xb:Q", scale=X_SCALE), text="label:N")
)

title = "column-stratigraphic · python · altair · anyplot.ai"
chart = (
    alt.layer(
        rects,
        brick_layer,
        glyph_layer,
        wave_halo,
        wave_line,
        formation_labels,
        thickness_labels,
        bracket,
        bracket_ticks,
        period_labels,
        gap_leader,
        gap_labels,
    )
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            title,
            fontSize=16,
            anchor="middle",
            offset=10,
            color=INK,
            subtitle="Synthetic section, Cambrian to Permian",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=4,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save: PNG at 4x, then pad (never crop) to the exact landscape target
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
