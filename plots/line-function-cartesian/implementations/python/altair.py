""" anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-25
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the curve is a single series

# Constants: the function f(x) = 1/sin(x) − 2 and the window it is drawn in
OFFSET = 2  # f(x) = 1/sin(x) − OFFSET
X_MIN, X_MAX = -3.5, 6.7
Y_MIN, Y_MAX = -6.4, 4.6
FORMULA = f"f(x) = 1/sin(x) − {OFFSET}"
MAXIMUM = "local maximum"
MINIMUM = "local minimum"
ROOT = "root"


def fmt(v):
    """Coordinate text: whole numbers bare, else at most two decimals (two significant digits when tiny)."""
    if np.isnan(v):
        return ""
    if abs(v - round(v)) < 1e-9:
        text = f"{round(v) + 0:d}"
    elif abs(v) < 0.01:
        text = f"{v:.2g}"
    else:
        text = f"{v:.2f}".rstrip("0").rstrip(".")
    return text.replace("-", "−")


def pi_text(k, den=1):
    """Text for k·π/den, for example 2π, π/2, −π, 3π/2 or 0."""
    if k == 0:
        return "0"
    num = "π" if abs(k) == 1 else f"{abs(k)}π"
    return ("−" if k < 0 else "") + num + (f"/{den}" if den > 1 else "")


# Columns: set these to your table's column names
SEGMENT = "segment"  # role: segment
X = "x"  # role: x
Y = "y"  # role: y
POINT = "point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("curve.csv")
# Vertical asymptotes of 1/sin(x) lie where sin(x) = 0, i.e. at the multiples of π
asymptotes = np.arange(np.ceil(X_MIN / np.pi), np.floor(X_MAX / np.pi) + 1) * np.pi
edges = np.concatenate([[X_MIN], asymptotes, [X_MAX]])

# Key points from the formula: sin(x) = 1/OFFSET gives the roots, cos(x) = 0 the turning points
roots = np.array([np.arcsin(1 / OFFSET), np.pi - np.arcsin(1 / OFFSET)])
turning = (np.arange(np.ceil(X_MIN / np.pi - 0.5), np.floor(X_MAX / np.pi - 0.5) + 1) + 0.5) * np.pi
key_x = np.concatenate([roots, turning])
key_x = key_x[(key_x > X_MIN) & (key_x < X_MAX)]


def f(x):
    return 1 / np.sin(x) - OFFSET


pieces = []
for number, (lo, hi) in enumerate(zip(edges[:-1], edges[1:], strict=True), start=1):
    # Dense towards an asymptote so y leaves the shown range; the plot edge ends exactly at the window
    a = lo + 1e-4 if lo in asymptotes else lo
    b = hi - 1e-4 if hi in asymptotes else hi
    xs = a + (b - a) * (1 - np.cos(np.pi * np.linspace(0, 1, 200))) / 2
    xs = np.union1d(xs, key_x[(key_x > lo) & (key_x < hi)])
    piece = pd.DataFrame({SEGMENT: number, X: xs, Y: f(xs), POINT: ""})
    for kx in key_x[(key_x > lo) & (key_x < hi)]:
        row = np.isclose(piece[X], kx, atol=1e-12)
        is_root = np.any(np.isclose(roots, kx))
        piece.loc[row, Y] = 0.0 if is_root else f(kx)
        piece.loc[row, POINT] = ROOT if is_root else (MAXIMUM if f(kx + 0.1) < f(kx) else MINIMUM)
    pieces.append(piece)

df = pd.concat(pieces, ignore_index=True)

# Plot: reads only df and the constants above
# Vertical asymptotes: the inner ends of the pieces, which lie at the multiples of π
inner_ends = np.unique(np.concatenate([df.groupby(SEGMENT)[X].min(), df.groupby(SEGMENT)[X].max()]))
inner_ends = inner_ends[(inner_ends > df[X].min()) & (inner_ends < df[X].max())]
asymptotes = np.unique(np.round(inner_ends / np.pi) * np.pi)
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_F, Y_F, SEG_F = X.translate(ESCAPE), Y.translate(ESCAPE), SEGMENT.translate(ESCAPE)

scale_x = alt.Scale(domain=[X_MIN, X_MAX], nice=False, zero=False)
scale_y = alt.Scale(domain=[Y_MIN, Y_MAX], nice=False, zero=False)
# The helper tables below hold their positions in at_x and at_y, so they never clash with the names of df's columns
enc_x = alt.X("at_x", type="quantitative", scale=scale_x, axis=None)
enc_y = alt.Y("at_y", type="quantitative", scale=scale_y, axis=None)

# Curve: one line per segment, never joined across an asymptote, cut off at the plot edge
line = (
    alt.Chart(df)
    .mark_line(color=BRAND, strokeWidth=3.5, clip=True)
    .encode(
        x=alt.X(X_F, type="quantitative", scale=scale_x, axis=None, title=X),
        y=alt.Y(Y_F, type="quantitative", scale=scale_y, axis=None, title=Y),
        detail=alt.Detail(SEG_F, type="nominal"),
    )
)

# Dashed asymptotes, lighter than the curve, running across the whole plot area
asym_df = pd.DataFrame({"at_x": asymptotes, "at_y": Y_MIN, "y2": Y_MAX})
asym = (
    alt.Chart(asym_df)
    .mark_rule(color=INK_SOFT, strokeWidth=1.6, strokeDash=[9, 7], opacity=0.55)
    .encode(x=enc_x, y=enc_y, y2="y2")
)
# Equation next to its own line, on the side where the curve runs away from the line, near the top
free_right = np.cos(asymptotes) < 0
asym_names = ["x = " + pi_text(round(a / np.pi)) for a in asymptotes]
asym_labels = pd.DataFrame({"at_x": asymptotes, "at_y": 3.2, "t": asym_names, "right": free_right})
asym_text = [
    alt.Chart(asym_labels[asym_labels["right"] == right])
    .mark_text(
        align="left" if right else "right", baseline="middle", dx=8 if right else -8, fontSize=12, color=INK_SOFT
    )
    .encode(x=enc_x, y=enc_y, text="t")
    for right in (True, False)
]

# Axes through the origin, each ending in an arrowhead with its name beside it
axes = (
    alt.Chart(pd.DataFrame({"at_x": [X_MIN, 0], "x2": [X_MAX, 0], "at_y": [0, Y_MIN], "y2": [0, Y_MAX]}))
    .mark_rule(color=INK_SOFT, strokeWidth=1.6)
    .encode(x=enc_x, x2="x2", y=enc_y, y2="y2")
)
arrows = (
    alt.Chart(pd.DataFrame({"at_x": [X_MAX, 0], "at_y": [0, Y_MAX], "shape": ["triangle-right", "triangle-up"]}))
    .mark_point(filled=True, size=170, color=INK_SOFT, opacity=1)
    .encode(x=enc_x, y=enc_y, shape=alt.Shape("shape", type="nominal", scale=None))
)
x_name = (
    alt.Chart(pd.DataFrame({"at_x": [X_MAX], "at_y": [0], "t": [X]}))
    .mark_text(align="right", baseline="top", dx=-4, dy=12, fontSize=14, color=INK, fontStyle="italic")
    .encode(x=enc_x, y=enc_y, text="t")
)
y_name = (
    alt.Chart(pd.DataFrame({"at_x": [0], "at_y": [Y_MAX], "t": [Y]}))
    .mark_text(align="right", baseline="middle", dx=-14, fontSize=14, color=INK, fontStyle="italic")
    .encode(x=enc_x, y=enc_y, text="t")
)

# Tick labels beside the axis lines: multiples of π/2 on x (below the axis), whole numbers on y (on the side the
# curve leaves free: positive values left of the y axis, negative values right of it)
x_ticks = [k * np.pi / 2 for k in (-1, 1, 3)]
x_tick_df = pd.DataFrame({"at_x": x_ticks, "at_y": 0.0, "t": [pi_text(k, 2) for k in (-1, 1, 3)]})
tick_style = {"fontSize": 12, "color": INK_SOFT}
x_tick_layer = (
    alt.Chart(x_tick_df)
    .mark_text(align="center", baseline="top", dy=8, **tick_style)
    .encode(x=enc_x, y=enc_y, text="t")
)
y_ticks = [t for t in range(-6, 5, 2) if t != 0]
y_tick_df = pd.DataFrame({"at_x": 0.0, "at_y": y_ticks, "t": [fmt(t) for t in y_ticks]})
y_tick_df["positive"] = y_tick_df["at_y"] > 0
y_tick_layers = [
    alt.Chart(y_tick_df[y_tick_df["positive"] == positive])
    .mark_text(align="right" if positive else "left", baseline="middle", dx=-8 if positive else 8, **tick_style)
    .encode(x=enc_x, y=enc_y, text="t")
    for positive in (True, False)
]

# Key points: filled markers on the curve with name and calculated coordinates
keys = df[df[POINT] != ""].rename(columns={X: "at_x", Y: "at_y", POINT: "name"}).copy()
keys["coords"] = [f"({fmt(a)}, {fmt(b)})" for a, b in zip(keys["at_x"], keys["at_y"], strict=True)]
# Name over coordinates: two short lines keep neighbouring root labels apart while each stays beside its marker
keys["label"] = [f"{p}\n{c}" for p, c in zip(keys["name"], keys["coords"], strict=True)]
tooltip = [alt.Tooltip("name", title=POINT), alt.Tooltip("coords", title="Coordinates")]
markers = (
    alt.Chart(keys)
    .mark_circle(size=260, color=BRAND, opacity=1, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(x=enc_x, y=enc_y, tooltip=tooltip)
)

# Label sides: a maximum above, a minimum below; roots above the axis, on the side the curve leaves free
slope = df.groupby(SEGMENT, sort=False)[Y].transform(lambda s: s.diff().bfill().ffill())
keys["slope"] = slope.loc[keys.index]
keys["side"] = np.select(
    [keys["name"] == MAXIMUM, keys["name"] == MINIMUM, keys["slope"] < 0],
    ["above", "below", "upper-right"],
    default="upper-left",
)
# Vega anchors a multi-line label at its first line, so labels above a point move up by one more line
LINE_HEIGHT = 15
placements = {
    "above": {"align": "center", "baseline": "bottom", "dx": 0, "dy": -16 - LINE_HEIGHT},
    "below": {"align": "center", "baseline": "top", "dx": 0, "dy": 16},
    "upper-right": {"align": "left", "baseline": "bottom", "dx": 12, "dy": -8 - LINE_HEIGHT},
    "upper-left": {"align": "right", "baseline": "bottom", "dx": -12, "dy": -8 - LINE_HEIGHT},
}
label_layers = [
    alt.Chart(keys[keys["side"] == side])
    .mark_text(fontSize=12, color=INK, lineBreak="\n", lineHeight=LINE_HEIGHT, **placements[side])
    .encode(x=enc_x, y=enc_y, text="label")
    for side in keys["side"].unique()
]

# Formula, once, in the open space between the curve's two branches
formula = (
    alt.Chart(pd.DataFrame({"at_x": [np.pi / 2], "at_y": [2.6], "t": [FORMULA]}))
    .mark_text(align="center", baseline="middle", fontSize=14, color=INK_SOFT, fontStyle="italic")
    .encode(x=enc_x, y=enc_y, text="t")
)

title = "line-function-cartesian · python · altair · anyplot.ai"
chart = (
    alt.layer(
        asym,
        axes,
        line,
        arrows,
        x_name,
        y_name,
        *asym_text,
        x_tick_layer,
        *y_tick_layers,
        markers,
        *label_layers,
        formula,
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=round(16 * min(1.0, 67 / len(title))), color=INK, fontWeight="bold"),
    )
    .configure_view(stroke=None, fill=PAGE_BG)
)

# Save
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
