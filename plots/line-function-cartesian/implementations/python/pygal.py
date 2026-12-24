""" anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.optimize import brentq


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1, the one curve colour

# Constants: the formula of the example, an oral dose followed by an IV bolus
# (one-compartment model, first-order absorption and elimination)
ORAL_LEVEL = 15.0  # mg/L, F·D·ka / (V·(ka − ke)) for 500 mg into 40 L
KA = 1.2  # absorption rate (1/h)
KE = 0.2  # elimination rate (1/h)
BOLUS_LEVEL = 3.0  # mg/L, a 120 mg IV bolus into 40 L
BOLUS_TIME = 6.0  # h
LIMIT_LEVEL = 0.0  # C → 0 as t → ∞: the horizontal asymptote lies on the t axis
SUPERSCRIPT = str.maketrans("0123456789-.()t", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻·⁽⁾ᵗ")
FONT_PX = 40  # size of the text drawn on the plane
CHAR_PX = 0.56 * FONT_PX  # mean width of one character of DejaVu Sans


def oral(t):
    """Concentration from the oral dose alone."""
    return ORAL_LEVEL * (np.exp(-KE * t) - np.exp(-KA * t))


def fmt(v):
    """A coordinate rounded to two decimals, or two significant digits below 0.01."""
    if abs(v - round(v)) < 5e-3:
        return f"{round(v):d}"
    if abs(v) < 0.01:
        return f"{v:.2g}"
    return f"{v:.2f}".rstrip("0")


FORMULAS = [
    f"C(t) = {fmt(ORAL_LEVEL)} (e{f'-{KE}t'.translate(SUPERSCRIPT)} − e{f'-{KA}t'.translate(SUPERSCRIPT)})"
    f"   for 0 ≤ t < {fmt(BOLUS_TIME)}",
    f"C(t) = {fmt(ORAL_LEVEL)} (e{f'-{KE}t'.translate(SUPERSCRIPT)} − e{f'-{KA}t'.translate(SUPERSCRIPT)})"
    f" + {fmt(BOLUS_LEVEL)} e{f'-{KE}(t-{fmt(BOLUS_TIME)})'.translate(SUPERSCRIPT)}   for t ≥ {fmt(BOLUS_TIME)}",
]
ASYMPTOTE = f"C = {fmt(LIMIT_LEVEL)}"
# Names of the key points, as the point column writes them
ROOT, OPEN_END, FILLED_END = "root", "open end", "filled end"

# Columns: set these to your table's column names
SEGMENT = "Segment"  # role: segment
TIME = "t (h)"  # role: x
CONC = "C (mg/L)"  # role: y
POINT = "Point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("plasma_level.csv")
t_end = 16.0
t_root = brentq(oral, -0.5, 1.0)  # where the oral curve is zero
t_max = np.log(KA / KE) / (KA - KE)  # where its derivative is zero
pieces = [np.linspace(t_root, BOLUS_TIME, 400), np.linspace(BOLUS_TIME, t_end, 600)]
rows = []
for seg, t in enumerate(pieces, start=1):
    c = oral(t) + (BOLUS_LEVEL * np.exp(-KE * (t - BOLUS_TIME)) if seg == 2 else 0.0)
    rows += [{SEGMENT: seg, TIME: ti, CONC: ci, POINT: ""} for ti, ci in zip(t, c, strict=True)]
names = [ROOT] + (["y-intercept"] if np.isclose(t_root, 0.0) else [])
rows[0][POINT] = " and ".join(names)
rows[len(pieces[0]) - 1][POINT] = OPEN_END
rows[len(pieces[0])][POINT] = FILLED_END
rows.append({SEGMENT: 1, TIME: t_max, CONC: oral(t_max), POINT: "maximum"})
df = pd.DataFrame(rows).sort_values([SEGMENT, TIME], kind="stable").reset_index(drop=True)

# Plot: reads only df and the constants above
x_lo = -0.07 * df[TIME].max()
x_hi = df[TIME].max() * 1.07
y_lo = -0.2 * df[CONC].max()
y_hi = df[CONC].max() * 1.21
plot_w, plot_h = 3160.0, 1699.0  # pixel size of the plot area on the canvas
ux = (x_hi - x_lo) / plot_w  # data units per pixel, horizontally
uy = (y_hi - y_lo) / plot_h  # and vertically


def nice_step(span):
    """A 1-2-5 tick step giving about ten ticks over the span."""
    raw = span / 10
    mag = 10 ** np.floor(np.log10(raw))
    return mag * min((m for m in (1, 2, 5, 10) if m * mag >= raw))


def text_at(x, y, text, dx=0, dy=0, ha="left"):
    """A text-only datum whose text starts dx px right of (x, y), its middle dy px above it."""
    shift = {"left": 0, "center": len(text) * CHAR_PX / 2, "right": len(text) * CHAR_PX}[ha]
    px = dx - shift - FONT_PX  # pygal sets a label one font size right of its point
    py = dy + FONT_PX * 4 / 3 - FONT_PX * 0.35  # and its baseline 4/3 font sizes below it
    return {"value": (float(x + px * ux), float(y + py * uy)), "label": text, "node": {"r": 0}}


title = "Plasma Level after an IV Bolus · line-function-cartesian · python · pygal · anyplot.ai"
colors = []
chart = pygal.XY(
    width=3200,
    height=1800,
    title=title,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(x_lo, x_hi),
    range=(y_lo, y_hi),
    allow_interruptions=True,
    print_labels=True,
    explicit_size=True,
    margin=20,
)

# Axis lines through the origin, each with an open arrowhead on its positive end
head_x, head_y = 34 * ux, 34 * uy
wing_x, wing_y = 16 * ux, 16 * uy
axes = [(x_lo, 0.0), (x_hi, 0.0), (x_hi - head_x, wing_y), (x_hi, 0.0), (x_hi - head_x, -wing_y), None]
axes += [(0.0, y_lo), (0.0, y_hi), (-wing_x, y_hi - head_y), (0.0, y_hi), (wing_x, y_hi - head_y)]
chart.add("Axes", axes, stroke_style={"linejoin": "round"}, show_dots=False)
colors.append(INK)

# Ticks with their labels beside the axis lines; the origin carries no 0
x_step, y_step = nice_step(x_hi), nice_step(y_hi)
x_ticks = np.arange(x_step, x_hi - 3 * x_step / 4, x_step)
y_ticks = np.arange(y_step, y_hi - y_step / 2, y_step)
tick_marks = []
for v in x_ticks:
    tick_marks += [(float(v), -12 * uy), (float(v), 12 * uy), None]
for v in y_ticks:
    tick_marks += [(-12 * ux, float(v)), (12 * ux, float(v)), None]
chart.add("Ticks", tick_marks, show_dots=False)
colors.append(INK)
tick_labels = [text_at(v, 0.0, fmt(v), dy=-40, ha="center") for v in x_ticks]
tick_labels += [text_at(0.0, v, fmt(v), dx=-24, ha="right") for v in y_ticks]
tick_labels += [text_at(x_hi, 0.0, TIME, dx=-10, dy=-48, ha="right"), text_at(0.0, y_hi, CONC, dx=30, dy=-14)]
tick_labels += [text_at(x_hi - 0.85 * x_step, 0.0, ASYMPTOTE, dy=40, ha="center")]
chart.add("Axis text", tick_labels, stroke=False)
colors.append(INK)

# The curve: one line per segment, never joined across the jump
for seg, piece in df.groupby(SEGMENT, sort=False):
    chart.add(
        f"Segment {seg}",
        list(zip(piece[TIME].astype(float), piece[CONC].astype(float), strict=True)),
        stroke_style={"linecap": "round"},
        show_dots=False,
    )
    colors.append(BRAND)

# Key points: filled markers, a ring for the open end of the jump
keys = df[df[POINT].fillna("").astype(str) != ""]
markers, centres, key_labels = [], [], []
for _, row in keys.iterrows():
    x, y, name = float(row[TIME]), float(row[CONC]), str(row[POINT])
    coords = f"({fmt(x)}, {fmt(y)})"
    ring = OPEN_END in name
    markers.append({"value": (x, y), "node": {"r": 16}})
    if ring:
        centres.append({"value": (x, y), "style": f"fill: {PAGE_BG}; stroke: {PAGE_BG}", "node": {"r": 10}})
    if ring or FILLED_END in name:
        key_labels.append(text_at(x, y, coords, dx=34 if ring else -34, ha="left" if ring else "right"))
    elif ROOT in name:
        key_labels.append(text_at(x, y, f"{name} {coords}", dx=40, dy=-130))
    else:
        key_labels.append(text_at(x, y, f"{name} {coords}", dy=56, ha="center"))
chart.add("Key points", markers, stroke=False)
colors.append(BRAND)
chart.add("Open ends", centres, stroke=False)  # page-coloured centres turn those markers into rings
colors.append(PAGE_BG)
chart.add("Point labels", key_labels, stroke=False)
colors.append(INK)

# Leader from the root label up to its marker
root = keys[keys[POINT].astype(str).str.contains(ROOT)]
for _, row in root.iterrows():
    x, y = float(row[TIME]), float(row[CONC])
    chart.add("Leader", [(x + 14 * ux, y - 14 * uy), (x + 52 * ux, y - 96 * uy)], show_dots=False)
    colors.append(INK_MUTED)

# The formula, one line per piece, in the open space right of the jump
formula_x = df[TIME].max() * 0.47
formula_labels = [
    text_at(formula_x, y_hi, line, dy=-110 - 70 * i) for i, line in enumerate(FORMULAS[: df[SEGMENT].nunique()])
]
chart.add("Formula", formula_labels, stroke=False)
colors.append(INK)

chart.style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(colors),
    font_family="DejaVu Sans, sans-serif",
    value_colors=(INK,) * len(colors),
    title_font_size=round(66 * 67 / len(title)),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=FONT_PX,
    value_label_font_size=FONT_PX,
    tooltip_font_size=36,
    stroke_width=6,  # pygal styles every line alike: axes, ticks and the curve
    stroke_opacity="1",
    opacity="1",
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
