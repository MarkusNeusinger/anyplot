"""anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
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

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Standard DNA colors (semantic exception of the style guide), taken from the Imprint palette:
# A = green, C = blue, G = ochre (orange), T = matte red
NUCLEOTIDE_COLORS = {"A": IMPRINT_PALETTE[0], "C": IMPRINT_PALETTE[2], "G": IMPRINT_PALETTE[3], "T": IMPRINT_PALETTE[4]}

# Columns: set these to your table's column names
POSITION = "Position"  # role: position
LETTER = "Nucleotide"  # role: letter
FREQUENCY = "Frequency"  # role: frequency
BITS = "Information content (bits)"  # role: extra

# Data: ETS-family transcription factor binding motif (CCGGAAGT core); replace with your own
# long table, for example df = pd.read_csv("motif.csv") with one row per position and letter
frequencies = [
    {"A": 0.30, "C": 0.25, "G": 0.20, "T": 0.25},  # pos 1: low conservation
    {"A": 0.05, "C": 0.80, "G": 0.05, "T": 0.10},  # pos 2: C dominant
    {"A": 0.02, "C": 0.02, "G": 0.94, "T": 0.02},  # pos 3: G highly conserved
    {"A": 0.02, "C": 0.02, "G": 0.94, "T": 0.02},  # pos 4: G highly conserved
    {"A": 0.90, "C": 0.03, "G": 0.04, "T": 0.03},  # pos 5: A dominant
    {"A": 0.85, "C": 0.05, "G": 0.05, "T": 0.05},  # pos 6: A dominant
    {"A": 0.10, "C": 0.10, "G": 0.15, "T": 0.65},  # pos 7: T dominant
    {"A": 0.25, "C": 0.25, "G": 0.25, "T": 0.25},  # pos 8: no conservation
    {"A": 0.10, "C": 0.10, "G": 0.10, "T": 0.70},  # pos 9: T dominant
    {"A": 0.20, "C": 0.30, "G": 0.20, "T": 0.30},  # pos 10: slight C/T bias
]
df = pd.DataFrame(
    [
        {POSITION: pos, LETTER: letter, FREQUENCY: freq}
        for pos, freqs in enumerate(frequencies, start=1)
        for letter, freq in freqs.items()
    ]
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
GLYPH_WIDTH = 0.84  # share of the position's column that a letter fills


def ring(start, stop, rx, ry):
    """Points of an elliptical arc around the centre of the unit square, angles in degrees."""
    t = np.radians(np.linspace(start, stop, 60))
    return np.column_stack([0.5 + rx * np.cos(t), 0.5 + ry * np.sin(t)])


# Block letters in the unit square: outer contour first, holes after
GLYPHS = {
    "A": [
        np.array([(0, 0), (0.2, 0), (0.27, 0.22), (0.73, 0.22), (0.8, 0), (1, 0), (0.6, 1), (0.4, 1)]),
        np.array([(0.33, 0.4), (0.67, 0.4), (0.5, 0.8)]),
    ],
    "C": [np.vstack([ring(40, 320, 0.5, 0.5), ring(320, 40, 0.3, 0.32)])],
    "G": [
        np.vstack([ring(40, 360, 0.5, 0.5), [(0.52, 0.5), (0.52, 0.34)], [(0.76, 0.34)], ring(335, 40, 0.3, 0.32)[1:]])
    ],
    "T": [np.array([(0, 1), (1, 1), (1, 0.84), (0.59, 0.84), (0.59, 0), (0.41, 0), (0.41, 0.84), (0, 0.84)])],
}
UNIT_SQUARE = [np.array([(0, 0), (1, 0), (1, 1), (0, 1)])]


# Information content per position and each letter's slice of the stack, most frequent on top
letters = list(NUCLEOTIDE_COLORS)
max_bits = np.log2(df[LETTER].nunique())
df = df.sort_values([POSITION, FREQUENCY], kind="stable").reset_index(drop=True)
entropy = -df[FREQUENCY].where(df[FREQUENCY] > 0, 1.0).mul(np.log2(df[FREQUENCY].where(df[FREQUENCY] > 0, 1.0)))
df[BITS] = max_bits - entropy.groupby(df[POSITION]).transform("sum")
df["height"] = df[BITS] * df[FREQUENCY]
df["y_end"] = df.groupby(POSITION)["height"].cumsum()
df["y_start"] = df["y_end"] - df["height"]

# Every letter becomes a polygon stretched from its stack slice's bottom to its top
vertices = []
for row in df.itertuples(index=False):
    for part, poly in enumerate(GLYPHS.get(row[df.columns.get_loc(LETTER)], UNIT_SQUARE)):
        position = row[df.columns.get_loc(POSITION)]
        xs = position + (poly[:, 0] - 0.5) * GLYPH_WIDTH
        ys = row.y_start + poly[:, 1] * row.height
        for k, (x, y) in enumerate(zip(xs, ys, strict=True)):
            vertices.append(
                {
                    POSITION: position,
                    LETTER: row[df.columns.get_loc(LETTER)],
                    "glyph": f"{position}-{row[df.columns.get_loc(LETTER)]}-{part}",
                    "is_hole": part > 0,
                    "x": x,
                    "y": y,
                    "order": k,
                }
            )
outline = pd.DataFrame(vertices)

x_axis = alt.Axis(
    values=sorted(df[POSITION].unique().tolist()),
    labelFontSize=10,
    titleFontSize=12,
    labelAngle=0,
    tickSize=0,
    domainWidth=0,
    titlePadding=10,
    grid=False,
)
y_axis = alt.Axis(
    labelFontSize=10,
    titleFontSize=12,
    tickCount=5,
    format=".1f",
    tickSize=0,
    domainWidth=0,
    titlePadding=10,
    grid=True,
    gridWidth=0.5,
)
x_enc = alt.X(
    "x:Q",
    title=POSITION,
    scale=alt.Scale(domain=[df[POSITION].min() - 0.5, df[POSITION].max() + 0.5], nice=False),
    axis=x_axis,
)
y_enc = alt.Y("y:Q", title=BITS, scale=alt.Scale(domain=[0, max_bits], nice=False), axis=y_axis)
glyph_mark = {"filled": True, "interpolate": "linear-closed", "strokeWidth": 0}

letter_shapes = (
    alt.Chart(outline[~outline["is_hole"]])
    .mark_line(**glyph_mark)
    .encode(
        x=x_enc,
        y=y_enc,
        detail="glyph:N",
        order="order:Q",
        color=alt.Color(
            f"{LETTER.translate(ESCAPE)}:N",
            title=LETTER,
            sort=letters,
            scale=alt.Scale(domain=letters, range=[NUCLEOTIDE_COLORS[k] for k in letters]),
            legend=alt.Legend(
                titleFontSize=11,
                labelFontSize=10,
                orient="right",
                symbolType="square",
                symbolSize=260,
                symbolStrokeWidth=0,
                symbolOpacity=1,
                titlePadding=6,
                padding=10,
            ),
        ),
        tooltip=[
            alt.Tooltip(f"{POSITION}:O", title=POSITION),
            alt.Tooltip(f"{LETTER.translate(ESCAPE)}:N", title=LETTER),
        ],
    )
)
# Counters (the hole of an A) are cut back out in the page color
letter_holes = (
    alt.Chart(outline[outline["is_hole"]])
    .mark_line(**glyph_mark, color=PAGE_BG)
    .encode(x=x_enc, y=y_enc, detail="glyph:N", order="order:Q")
)

chart = alt.layer(letter_shapes, letter_holes).properties(
    width=800,
    height=450,
    autosize=alt.AutoSizeParams(type="fit", contains="padding"),
    padding=10,
    background=PAGE_BG,
    title=alt.Title(
        "sequence-logo-basic · python · altair · anyplot.ai",
        fontSize=16,
        fontWeight="bold",
        anchor="middle",
        color=INK,
        offset=12,
    ),
)
chart = (
    chart.configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, gridColor=INK, gridOpacity=0.15
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save: PNG at 3200 x 1800 (scale factor 4), plus the interactive HTML
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
