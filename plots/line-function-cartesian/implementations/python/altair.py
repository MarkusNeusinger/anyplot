""" anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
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

# Constants: the managed herd's growth model, ΔN = rN(1 − N/K), minus a fixed cull once N reaches the threshold
GROWTH_RATE = 0.4  # r, per year
CAPACITY = 1000  # K, deer
THRESHOLD = 400  # hunting season opens from this herd size on, deer
HARVEST = 60  # deer culled per year while the season is open
FORMULA = [
    f"ΔN = {GROWTH_RATE}·N·(1 − N/{CAPACITY})   for N < {THRESHOLD}",
    f"ΔN = {GROWTH_RATE}·N·(1 − N/{CAPACITY}) − {HARVEST}   for N ≥ {THRESHOLD}",
]
MAXIMUM = "maximum"
MINIMUM = "minimum"
OPEN_END = "open end"
FILLED_END = "filled end"


def fmt(v):
    """Coordinate text: whole numbers bare, else at most two decimals (two significant digits when tiny)."""
    if float(v).is_integer():
        text = f"{v + 0.0:.0f}"
    elif abs(v) < 0.01:
        text = f"{v:.2g}"
    else:
        text = f"{v:.2f}".rstrip("0").rstrip(".")
    return text.replace("-", "−")


def nice_step(span, target=9):
    """1-2-5 step that gives about `target` ticks over `span`."""
    raw = span / target
    base = 10 ** np.floor(np.log10(raw))
    return next(m * base for m in (1, 2, 5, 10) if m * base >= raw)


# Columns: set these to your table's column names
SEGMENT = "Segment"  # role: segment
HERD = "Herd size N (deer)"  # role: x
CHANGE = "Net change ΔN (deer per year)"  # role: y
POINT = "Point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("curve.csv")
herd_max = 1050


def growth(n):
    return GROWTH_RATE * n * (1 - n / CAPACITY)


# Piece 1, no hunting: roots of rN(1 − N/K) are 0 and K; the curve approaches its value at the threshold
roots_1 = [r for r in (0.0, float(CAPACITY)) if 0 <= r < THRESHOLD]
n_1 = np.union1d(np.linspace(0, THRESHOLD, 400), roots_1)
piece_1 = pd.DataFrame({SEGMENT: 1, HERD: n_1, CHANGE: growth(n_1), POINT: ""})
piece_1.loc[piece_1[HERD].isin(roots_1), POINT] = "root"
piece_1.loc[piece_1[HERD] == 0, POINT] = " and ".join(["root"] * (0.0 in roots_1) + ["y-intercept"])
piece_1.loc[piece_1.index[-1], POINT] = OPEN_END

# Piece 2, hunting: vertex of the parabola at K/2, roots of rN(1 − N/K) = H from the quadratic formula
vertex = CAPACITY / 2
disc = np.sqrt(1 - 4 * HARVEST / (GROWTH_RATE * CAPACITY))
roots_2 = [r for r in (vertex * (1 - disc), vertex * (1 + disc)) if THRESHOLD <= r <= herd_max]
n_2 = np.union1d(np.linspace(THRESHOLD, herd_max, 650), [vertex, *roots_2])
piece_2 = pd.DataFrame({SEGMENT: 2, HERD: n_2, CHANGE: growth(n_2) - HARVEST, POINT: ""})
piece_2.loc[piece_2[HERD] == vertex, POINT] = MAXIMUM
piece_2.loc[piece_2[HERD].isin(roots_2), [CHANGE, POINT]] = [0.0, "root"]
piece_2.loc[piece_2.index[0], POINT] = FILLED_END

df = pd.concat([piece_1, piece_2], ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_F, Y_F, SEG_F = HERD.translate(ESCAPE), CHANGE.translate(ESCAPE), SEGMENT.translate(ESCAPE)

curve = df.dropna(subset=[HERD, CHANGE])
x_min, x_max = min(curve[HERD].min(), 0), max(curve[HERD].max(), 0)
y_min, y_max = min(curve[CHANGE].min(), 0), max(curve[CHANGE].max(), 0)
x_span, y_span = x_max - x_min, y_max - y_min
x_lo, x_hi = x_min - 0.10 * x_span, x_max + 0.05 * x_span
y_lo, y_hi = y_min - 0.10 * y_span, y_max + 0.16 * y_span
scale_x = alt.Scale(domain=[x_lo, x_hi], nice=False, zero=False)
scale_y = alt.Scale(domain=[y_lo, y_hi], nice=False, zero=False)
enc_x = alt.X("x", type="quantitative", scale=scale_x, axis=None)
enc_y = alt.Y("y", type="quantitative", scale=scale_y, axis=None)

# Curve: one line per segment, never joined across the jump
line = (
    alt.Chart(curve)
    .mark_line(color=BRAND, strokeWidth=3.5, clip=True)
    .encode(
        x=alt.X(X_F, type="quantitative", scale=scale_x, axis=None, title=HERD),
        y=alt.Y(Y_F, type="quantitative", scale=scale_y, axis=None, title=CHANGE),
        detail=alt.Detail(SEG_F, type="nominal"),
    )
)

# Axes through the origin, each ending in an arrowhead with its name beside it
axes = (
    alt.Chart(pd.DataFrame({"x": [x_lo, 0], "x2": [x_hi, 0], "y": [0, y_lo], "y2": [0, y_hi]}))
    .mark_rule(color=INK_SOFT, strokeWidth=1.6)
    .encode(x=enc_x, x2="x2", y=enc_y, y2="y2")
)
arrows = (
    alt.Chart(pd.DataFrame({"x": [x_hi, 0], "y": [0, y_hi], "shape": ["triangle-right", "triangle-up"]}))
    .mark_point(filled=True, size=170, color=INK_SOFT, opacity=1)
    .encode(x=enc_x, y=enc_y, shape=alt.Shape("shape", type="nominal", scale=None))
)
x_name = (
    alt.Chart(pd.DataFrame({"x": [x_hi], "y": [0], "t": [HERD]}))
    .mark_text(align="right", baseline="top", dx=-6, dy=30, fontSize=13, color=INK)
    .encode(x=enc_x, y=enc_y, text="t")
)
y_name = (
    alt.Chart(pd.DataFrame({"x": [0], "y": [y_hi], "t": [CHANGE]}))
    .mark_text(align="left", baseline="middle", dx=14, dy=4, fontSize=13, color=INK)
    .encode(x=enc_x, y=enc_y, text="t")
)

# Tick labels beside the axis lines; no 0 at the origin, whose key point label already says (0, 0)
x_step, y_step = nice_step(x_span), nice_step(y_span)
x_ticks = [t for t in np.arange(np.ceil(x_min / x_step), np.floor(x_max / x_step) + 1) * x_step if t != 0]
y_ticks = [t for t in np.arange(np.ceil(y_min / y_step), np.floor(y_max / y_step) + 1) * y_step if t != 0]
band, half_width = 0.07 * (y_hi - y_lo), 0.035 * (x_hi - x_lo)
on_axis = curve.loc[(curve[POINT].fillna("").astype(str) != "") & (curve[CHANGE] == 0), HERD]
x_ticks = [t for t in x_ticks if not (on_axis - t).abs().lt(half_width).any()]
x_tick_df = pd.DataFrame({"x": x_ticks, "y": 0.0, "t": [fmt(t) for t in x_ticks]})
x_tick_df["above"] = [
    bool(curve.loc[(curve[HERD] - t).abs() < half_width, CHANGE].between(-band, 0.2 * band).any()) for t in x_ticks
]
tick_style = {"fontSize": 11, "color": INK_SOFT}
x_tick_layers = [
    alt.Chart(x_tick_df[x_tick_df["above"] == above])
    .mark_text(align="center", baseline="bottom" if above else "top", dy=-8 if above else 8, **tick_style)
    .encode(x=enc_x, y=enc_y, text="t")
    for above in (False, True)
]
y_tick_layer = (
    alt.Chart(pd.DataFrame({"x": 0.0, "y": y_ticks, "t": [fmt(t) for t in y_ticks]}))
    .mark_text(align="right", baseline="middle", dx=-8, **tick_style)
    .encode(x=enc_x, y=enc_y, text="t")
)

# Key points: filled markers on the curve, a ring with a page-coloured centre for the end that does not belong
keys = curve[curve[POINT].fillna("").astype(str) != ""].rename(columns={HERD: "x", CHANGE: "y", POINT: "point"})
keys = keys.assign(coords="(" + keys["x"].map(fmt) + ", " + keys["y"].map(fmt) + ")")
is_end = keys["point"].isin([OPEN_END, FILLED_END])
keys["label"] = np.where(is_end, keys["coords"], keys["point"] + " " + keys["coords"])
tooltip = [alt.Tooltip("point", title=POINT), alt.Tooltip("coords", title="Coordinates")]
filled = (
    alt.Chart(keys[keys["point"] != OPEN_END])
    .mark_circle(size=260, color=BRAND, opacity=1, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(x=enc_x, y=enc_y, tooltip=tooltip)
)
hollow = (
    alt.Chart(keys[keys["point"] == OPEN_END])
    .mark_point(size=260, filled=True, fill=PAGE_BG, stroke=BRAND, strokeWidth=3.5, opacity=1)
    .encode(x=enc_x, y=enc_y, tooltip=tooltip)
)

# Label sides: off the curve's local direction, read from the neighbouring rows of each key point
slope = curve.groupby(SEGMENT, sort=False)[CHANGE].transform(lambda s: s.diff().bfill().ffill())
keys["slope"] = slope.loc[keys.index]
end_top = keys.groupby("x")["y"].transform("max")
keys["side"] = np.select(
    [
        keys["point"].str.contains(MAXIMUM),
        keys["point"].str.contains(MINIMUM),
        is_end & (keys["y"] >= end_top),
        is_end,
        keys["slope"] < 0,
    ],
    ["above", "below", "upper-left", "lower-right", "upper-right"],
    default="lower-right-far",
)
placements = {
    "above": {"align": "center", "baseline": "bottom", "dx": 0, "dy": -16},
    "below": {"align": "center", "baseline": "top", "dx": 0, "dy": 16},
    "upper-left": {"align": "right", "baseline": "bottom", "dx": -12, "dy": -12},
    "lower-right": {"align": "left", "baseline": "top", "dx": 12, "dy": 12},
    "upper-right": {"align": "left", "baseline": "bottom", "dx": 10, "dy": -10},
    "lower-right-far": {"align": "left", "baseline": "top", "dx": 12, "dy": 30},
}
label_layers = [
    alt.Chart(keys[keys["side"] == side])
    .mark_text(fontSize=12, color=INK, **placements[side])
    .encode(x=enc_x, y=enc_y, text="label")
    for side in keys["side"].unique()
]

# Formula, once, in the open upper right away from the axes and the labels
formula = (
    alt.Chart(pd.DataFrame({"x": [x_hi - 0.03 * (x_hi - x_lo)], "y": [y_hi - 0.06 * (y_hi - y_lo)]}))
    .mark_text(
        text=FORMULA, align="right", baseline="top", fontSize=13, lineHeight=20, color=INK_SOFT, fontStyle="italic"
    )
    .encode(x=enc_x, y=enc_y)
)

title = "Deer Herd under Threshold Hunting · line-function-cartesian · python · altair · anyplot.ai"
chart = (
    alt.layer(axes, line, arrows, x_name, y_name, *x_tick_layers, y_tick_layer, hollow, filled, *label_layers, formula)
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
