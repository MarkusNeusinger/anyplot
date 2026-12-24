"""anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import itertools
import os
import textwrap
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, FixedTicker, HoverTool, Label, Range1d, Span, VeeHead
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1, the one curve colour

# Constants: the formula f(x) = NUM(x) / DEN(x), coefficients from the highest power down
NUM = [1, 0, -4]  # x² − 4
DEN = [1, 0, -1]  # x² − 1
SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def fmt(v):
    """A coordinate as a textbook writes it: whole numbers bare, else at most two decimals."""
    if abs(v - round(v)) < 1e-9:
        text = f"{round(v):d}"
    elif abs(v) < 0.01:
        text = f"{v:.2g}"
    else:
        text = f"{v:.2f}".rstrip("0").rstrip(".")
    return text.replace("-", "−")


def poly_text(coeffs):
    """A polynomial with real superscripts and minus signs, such as x² − 4."""
    deg = len(coeffs) - 1
    terms = []
    for k, c in enumerate(coeffs):
        power = deg - k
        if c == 0:
            continue
        mag = "" if abs(c) == 1 and power > 0 else fmt(abs(c))
        var = "" if power == 0 else "x" if power == 1 else "x" + str(power).translate(SUPERSCRIPT)
        terms.append(("− " if c < 0 else "+ ") + mag + var)
    text = " ".join(terms) or "0"
    return text[2:] if text.startswith("+ ") else "−" + text[2:] if text.startswith("− ") else text


# Columns: set these to your table's column names
SEGMENT = "segment"  # role: segment
X = "x"  # role: x
Y = "y"  # role: y
POINT = "point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("curve.csv")
x_lo, x_hi, rows_per_segment, gap = -5.0, 5.0, 600, 1e-3


def f(x):
    return np.polyval(NUM, x) / np.polyval(DEN, x)


def real_roots(coeffs):
    found = [r.real for r in np.roots(coeffs) if abs(r.imag) < 1e-9]
    return sorted(r for r in found if x_lo < r < x_hi and abs(np.polyval(DEN, r)) > 1e-12)


poles = sorted(r.real for r in np.roots(DEN) if abs(r.imag) < 1e-9 and x_lo < r.real < x_hi)
slope_num = np.polysub(np.polymul(np.polyder(NUM), DEN), np.polymul(NUM, np.polyder(DEN)))
names = {}
for r in real_roots(NUM):
    names.setdefault(round(r, 9), []).append("root")
if x_lo < 0 < x_hi and np.polyval(DEN, 0) != 0:
    names.setdefault(0.0, []).append("y-intercept")
for c in real_roots(slope_num):
    left, mid, right = f(np.array([c - 1e-4, c, c + 1e-4]))
    if mid > max(left, right) or mid < min(left, right):
        names.setdefault(round(c, 9), []).append("maximum" if mid > left else "minimum")

edges = [x_lo, *poles, x_hi]
pieces = []
for i, (a, b) in enumerate(pairwise(edges), start=1):
    xs = np.linspace(a + gap * (i > 1), b - gap * (i < len(edges) - 1), rows_per_segment)
    pieces.append(pd.DataFrame({SEGMENT: i, X: xs, Y: f(xs), POINT: None}))
key_x = np.array(sorted(names))
key_names = [", ".join(names[k][:-1]) + " and " + names[k][-1] if len(names[k]) > 1 else names[k][0] for k in key_x]
key_rows = pd.DataFrame(
    {SEGMENT: 1 + np.searchsorted(poles, key_x), X: key_x, Y: f(key_x) + 0.0, POINT: key_names}  # + 0.0 clears −0
)
df = pd.concat([*pieces, key_rows], ignore_index=True).sort_values([SEGMENT, X], kind="stable", ignore_index=True)

# Plot: reads only df, the constants and the formula coefficients above
labels = df[POINT].fillna("").astype(str).str.strip()
key = df[labels != ""].dropna(subset=[X, Y]).copy()
key[POINT] = labels[key.index]

x_min, x_max = np.nanmin(df[X]), np.nanmax(df[X])
x_pad = 0.05 * (x_max - x_min)
xr0, xr1 = min(x_min, 0) - x_pad, max(x_max, 0) + x_pad
ref = key[Y] if len(key) else df[Y].quantile([0.1, 0.9])
y_span = max(ref.max() - ref.min(), abs(ref.max()), abs(ref.min()), 1e-9)
yr0, yr1 = min(ref.min() - 1.5 * y_span, 0), max(ref.max() + 1.0 * y_span, 0)

# Asymptotes from the formula: real zeros of the denominator, and the polynomial part of NUM / DEN
vert = sorted(r.real for r in np.roots(DEN) if abs(r.imag) < 1e-9 and xr0 < r.real < xr1)
quotient, _ = np.polydiv(NUM, DEN)
slant = (quotient[0], quotient[1]) if len(quotient) == 2 else (0.0, quotient[-1]) if len(quotient) == 1 else None
if slant is None:
    slant_text = None
elif slant[0] == 0:
    slant_text = f"y = {fmt(slant[1])}"
else:
    slant_text = "y = " + poly_text([slant[0], slant[1]])

# Canvas geometry: the axes sit inside the frame, so only the title needs a border
ML, MR, MT, MB = 70, 70, 210, 60
FW, FH = 3200 - ML - MR, 1800 - MT - MB
TICK_PT, LABEL_PT, FORMULA_PT = 34, 32, 42


def to_px(x, y):
    return (np.asarray(x) - xr0) / (xr1 - xr0) * FW, (np.asarray(y) - yr0) / (yr1 - yr0) * FH


def to_data(px, py):
    return xr0 + px / FW * (xr1 - xr0), yr0 + py / FH * (yr1 - yr0)


def nice_ticks(lo, hi):
    raw = (hi - lo) / 10
    mag = 10 ** np.floor(np.log10(raw))
    step = mag * next(s for s in (1, 2, 5, 10) if s * mag >= raw)
    ticks = np.arange(np.ceil(lo / step) * step, hi - 0.4 * step, step)
    return [round(t, 10) for t in ticks if abs(t) > step / 2]


def box_points(x0, b, r, t):
    gx, gy = np.meshgrid(np.linspace(x0, r, max(2, int((r - x0) / 8))), np.linspace(b, t, max(2, int((t - b) / 8))))
    return np.column_stack([gx.ravel(), gy.ravel()])


def text_box(text, pt):
    lines = text.split("\n")
    return max(map(len, lines)) * pt * 1.333 * 0.56, len(lines) * pt * 1.333 * 1.2


def clearance(box, pts):
    x0, b, r, t = box
    if x0 < 10 or b < 10 or r > FW - 10 or t > FH - 10:
        return -1.0
    dx = np.maximum(np.maximum(x0 - pts[:, 0], pts[:, 0] - r), 0)
    dy = np.maximum(np.maximum(b - pts[:, 1], pts[:, 1] - t), 0)
    return float(np.hypot(dx, dy).min())


# Obstacles in frame pixels: the curve, the asymptotes, the axes and every label placed so far
ox, oy = to_px(0, 0)
obstacles = {
    "axes": np.vstack(
        [
            np.column_stack([np.arange(0, FW, 6), np.full(len(np.arange(0, FW, 6)), oy)]),
            np.column_stack([np.full(len(np.arange(0, FH, 6)), ox), np.arange(0, FH, 6)]),
        ]
    )
}
curve_pts = []
for _, rows in df.dropna(subset=[X, Y]).groupby(SEGMENT, sort=False):
    px, py = to_px(rows[X].to_numpy(float), rows[Y].to_numpy(float))
    py = np.clip(py, -60, FH + 60)
    if len(px) < 2:
        continue
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))])
    ss = np.linspace(0, s[-1], int(s[-1] / 5) + 2)
    curve_pts.append(np.column_stack([np.interp(ss, s, px), np.interp(ss, s, py)]))
obstacles["curve"] = np.vstack(curve_pts)
for a in vert:
    obstacles[f"x={a}"] = np.column_stack([np.full(len(np.arange(0, FH, 6)), to_px(a, 0)[0]), np.arange(0, FH, 6)])
if slant is not None:
    line_x = np.linspace(xr0, xr1, 800)
    lpx, lpy = to_px(line_x, slant[0] * line_x + slant[1])
    obstacles["slant"] = np.column_stack([lpx, lpy])[(lpy > 0) & (lpy < FH)]
key_px = np.column_stack(to_px(key[X].to_numpy(float), key[Y].to_numpy(float)))
obstacles["markers"] = key_px

# Ticks: no 0 at the origin, none where an asymptote's equation already gives the value,
# and none that the curve would run through
x_ticks, y_ticks = nice_ticks(xr0, xr1), nice_ticks(yr0, yr1)
tick_h = TICK_PT * 1.333 * 1.2
x_overrides, y_overrides = {}, {}
moved_labels = []
moved_ticks = []  # ticks whose label the curve would touch: (value, box, candidate shifts)
for t in x_ticks:
    w = text_box(fmt(t), TICK_PT)[0]
    tx = to_px(t, 0)[0]
    box = (tx - w / 2, oy - 14 - tick_h, tx + w / 2, oy - 14)
    if any(abs(t - a) < 1e-9 for a in vert):
        x_overrides[t] = ""
    elif clearance(box, obstacles["curve"]) < 4:
        x_overrides[t] = ""
        moved_ticks.append((t, box, [(-d, 0) for d in range(10, 140, 10)] + [(d, 0) for d in range(10, 140, 10)]))
    else:
        obstacles[f"xtick{t}"] = box_points(*box)
for t in y_ticks:
    w = text_box(fmt(t), TICK_PT)[0]
    ty = to_px(0, t)[1]
    box = (ox - 16 - w, ty - tick_h / 2, ox - 16, ty + tick_h / 2)
    on_slant = slant is not None and slant[0] == 0 and abs(t - slant[1]) < 1e-9
    if on_slant:
        y_overrides[t] = ""
    elif clearance(box, obstacles["curve"]) < 4:
        y_overrides[t] = ""
        moved_ticks.append((t, box, [(-dx, -dy) for dy in range(0, 90, 10) for dx in range(0, 110, 10)]))
    else:
        obstacles[f"ytick{t}"] = box_points(*box)
for t, (x0, b, r, tp), shifts in moved_ticks:
    # The label stays beside its axis, shifted the least that clears the curve and the markers
    near = np.vstack([obstacles["curve"], key_px])
    shifts = sorted(shifts, key=lambda d: np.hypot(*d))
    pick = next((d for d in shifts if clearance((x0 + d[0], b + d[1], r + d[0], tp + d[1]), near) >= 26), None)
    if pick is not None:
        box = (x0 + pick[0], b + pick[1], r + pick[0], tp + pick[1])
        obstacles[f"movedtick{t}"] = box_points(*box)
        moved_labels.append((t, box))
obstacles["names"] = np.vstack(
    [box_points(FW - 70, oy + 20, FW - 10, oy + 90), box_points(ox + 20, FH - 80, ox + 80, FH - 10)]
)

p = figure(
    width=3200,
    height=1800,
    title="line-function-cartesian · python · bokeh · anyplot.ai",
    x_range=Range1d(xr0, xr1),
    y_range=Range1d(yr0, yr1),
    toolbar_location=None,
    min_border_left=ML,
    min_border_right=MR,
    min_border_top=MT,
    min_border_bottom=MB,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    outline_line_color=None,
)

# Asymptotes: dashed and lighter than the curve; one that lies on an axis is drawn by the axis line
for a in vert:
    if abs(a) > 1e-9:
        p.add_layout(Span(location=a, dimension="height", line_color=INK_MUTED, line_width=4, line_dash=[22, 14]))
if slant is not None and slant != (0.0, 0.0):
    line_x = np.array([xr0, xr1])
    p.line(line_x, slant[0] * line_x + slant[1], line_color=INK_MUTED, line_width=4, line_dash=[22, 14])

# Curve: each segment its own line, never joined across a break
for _, rows in df.groupby(SEGMENT, sort=False):
    p.line(x=X, y=Y, source=ColumnDataSource(rows), line_color=BRAND, line_width=7)

# Key points: filled markers, a hollow ring only for the open end of a jump
is_open = key[POINT].str.contains("open end")
filled = p.scatter(
    x=X, y=Y, source=ColumnDataSource(key[~is_open]), size=30, fill_color=BRAND, line_color=None, level="overlay"
)
p.scatter(x=X, y=Y, source=ColumnDataSource(key[is_open]), size=30, fill_color=PAGE_BG, line_color=BRAND, line_width=6)
p.add_tools(
    HoverTool(renderers=[filled], tooltips=[("", f"@{{{POINT}}}"), (X, f"@{{{X}}}{{0.00}}"), (Y, f"@{{{Y}}}{{0.00}}")])
)

# Point labels: names and coordinates next to each marker, in the clearest nearby spot
asym_lines = [("vertical", to_px(a, 0)[0]) for a in vert] + ([("slant", slant)] if slant is not None else [])


def side(px, py, line):
    """Which side of an asymptote a pixel lies on: −1, 0 or 1."""
    kind, v = line
    if kind == "vertical":
        return np.sign(round(px - v, 6))
    x_data = to_data(px, py)[0]
    return np.sign(round(py - to_px(x_data, v[0] * x_data + v[1])[1], 6))


for (mx, my), (_, row) in zip(key_px, key.iterrows(), strict=True):
    coords = f"({fmt(row[X])}, {fmt(row[Y])})"
    text = coords if row[POINT].endswith("end") else f"{row[POINT]} {coords}"
    # A long label may wrap (coordinates kept on one line) to stay between the asymptotes around its marker
    nbsp = text.replace(coords, coords.replace(" ", " "))
    layouts = dict.fromkeys(
        "\n".join(textwrap.wrap(nbsp, n, break_on_hyphens=False)).replace(" ", " ") for n in (len(text), 24, 16, 12)
    )
    pts = np.vstack(list(obstacles.values()))
    best = None
    for pt, layout in itertools.product((LABEL_PT, LABEL_PT - 4), layouts):
        w, h = text_box(layout, pt)
        for r in (36, 80, 150, 240, 340, 460):
            for ang in np.radians(np.arange(0, 360, 45)):
                cx, cy = mx + r * np.cos(ang), my + r * np.sin(ang)
                left = cx if np.cos(ang) > 0.3 else cx - w if np.cos(ang) < -0.3 else cx - w / 2
                bottom = cy if np.sin(ang) > 0.3 else cy - h if np.sin(ang) < -0.3 else cy - h / 2
                box = (left, bottom, left + w, bottom + h)
                if any(side(box[0] + w / 2, box[1] + h / 2, a) * side(mx, my, a) < 0 for a in asym_lines):
                    continue  # the leader would cross an asymptote
                penalty = 2 * layout.count("\n") + 4 * (pt < LABEL_PT)
                # the leader runs from the marker to the text and must stay clear of the moved tick labels
                tight_right = box[0] + (box[2] - box[0]) * 0.5 / 0.56
                end = np.array([np.clip(mx, box[0], min(box[2], tight_right) + 4), np.clip(my, box[1], box[3])])
                leader = np.linspace([mx, my], end, 24)
                moved = [v for k, v in obstacles.items() if k.startswith("movedtick")]
                if moved and np.min(np.hypot(*(np.vstack(moved)[:, None, :] - leader[None]).transpose(2, 0, 1))) < 14:
                    penalty += 40
                score = min(clearance(box, pts), 26) - r / 1000 - penalty
                if best is None or score > best[0]:
                    best = (score, box, r, layout, pt)
    _, (bl, b, rr, t), radius, text, label_pt = best
    if radius > 36:
        tight_right = bl + (rr - bl) * 0.5 / 0.56  # the drawn text is narrower than its clearance box
        lx, ly = to_data(np.clip(mx, bl, min(rr, tight_right) + 4), np.clip(my, b, t))
        p.segment(x0=row[X], y0=row[Y], x1=lx, y1=ly, line_color=INK_MUTED, line_width=2.5)
    lx, ly = to_data(bl, b)
    p.add_layout(
        Label(
            x=lx,
            y=ly,
            text=text,
            text_color=INK,
            text_font_size=f"{label_pt}pt",
            text_align="left",
            text_baseline="bottom",
        )
    )
    obstacles[f"label{mx},{my}"] = box_points(bl, b, rr, t)

for t, box in moved_labels:
    lx, ly = to_data(box[0], box[1])
    p.add_layout(
        Label(
            x=lx,
            y=ly,
            text=fmt(t),
            text_color=INK_SOFT,
            text_font_size=f"{TICK_PT}pt",
            text_align="left",
            text_baseline="bottom",
        )
    )

# Asymptote labels: each equation beside its own line, preferring the top or the right end
asymptotes = [(f"x = {fmt(a)}", a) for a in vert]
if slant_text is not None:
    asymptotes.append((slant_text, None))
for text, a in asymptotes:
    w, h = text_box(text, LABEL_PT)
    pts = np.vstack([v for k, v in obstacles.items() if k != ("slant" if a is None else f"x={a}")])
    best = None
    if a is not None:
        ax_px = to_px(a, 0)[0]
        for top in np.arange(FH - 20, h + 20, -30):
            for left in (ax_px + 16, ax_px - 16 - w):
                score = min(clearance((left, top - h, left + w, top), pts), 26) - (FH - top) / 10000
                if best is None or score > best[0]:
                    best = (score, (left, top - h, left + w, top))
    else:
        for right in np.arange(FW - 20, w + 20, -30):
            span_x = np.array(to_data(np.array([right - w, right]), 0)[0])
            span_py = to_px(span_x, slant[0] * span_x + slant[1])[1]
            for box in (
                (right - w, span_py.max() + 14, right, span_py.max() + 14 + h),
                (right - w, span_py.min() - 14 - h, right, span_py.min() - 14),
            ):
                score = min(clearance(box, pts), 26) - (FW - right) / 10000
                if best is None or score > best[0]:
                    best = (score, box)
    _, (bl, b, rr, t) = best
    lx, ly = to_data(bl, b)
    p.add_layout(
        Label(
            x=lx,
            y=ly,
            text=text,
            text_color=INK_SOFT,
            text_font_size=f"{LABEL_PT}pt",
            text_font_style="italic",
            text_align="left",
            text_baseline="bottom",
        )
    )
    obstacles[f"asym-label{text}"] = box_points(bl, b, rr, t)

# Formula: printed once, in a clear spot as close to the curve as the clearance allows
formula = f"f(x) = ({poly_text(NUM)}) / ({poly_text(DEN)})"
w, h = text_box(formula, FORMULA_PT)
pts = np.vstack(list(obstacles.values()))
best = None
for left in np.arange(30, FW - w - 30, 40):
    for bottom in np.arange(30, FH - h - 30, 40):
        box = (left, bottom, left + w, bottom + h)
        near = clearance(box, obstacles["curve"])
        score = min(clearance(box, pts), 80) - near / 10000
        if best is None or score > best[0]:
            best = (score, box)
lx, ly = to_data(best[1][0], best[1][1])
p.add_layout(
    Label(
        x=lx,
        y=ly,
        text=formula,
        text_color=INK,
        text_font_size=f"{FORMULA_PT}pt",
        text_align="left",
        text_baseline="bottom",
    )
)

# Axes through the origin, each ending in an arrowhead with its name beside it
p.xaxis.fixed_location = 0
p.yaxis.fixed_location = 0
p.xaxis.ticker = FixedTicker(ticks=x_ticks)
p.yaxis.ticker = FixedTicker(ticks=y_ticks)
p.xaxis.major_label_overrides = x_overrides
p.yaxis.major_label_overrides = y_overrides
p.xaxis.major_label_text_font_size = f"{TICK_PT}pt"
p.yaxis.major_label_text_font_size = f"{TICK_PT}pt"
p.axis.major_label_text_color = INK_SOFT
p.axis.axis_line_color = INK_SOFT
p.axis.axis_line_width = 3
p.axis.major_tick_line_color = INK_SOFT
p.axis.major_tick_line_width = 3
p.axis.major_tick_in = 10
p.axis.major_tick_out = 10
p.axis.minor_tick_line_color = None
p.xaxis.major_label_standoff = 14
p.yaxis.major_label_standoff = 16
head = {"size": 44, "line_color": INK_SOFT, "fill_color": INK_SOFT, "line_width": 3}
p.add_layout(
    Arrow(
        end=VeeHead(**head),
        x_start=xr1 - 0.02 * (xr1 - xr0),
        y_start=0,
        x_end=xr1,
        y_end=0,
        line_color=INK_SOFT,
        line_width=3,
    )
)
p.add_layout(
    Arrow(
        end=VeeHead(**head),
        x_start=0,
        y_start=yr1 - 0.02 * (yr1 - yr0),
        x_end=0,
        y_end=yr1,
        line_color=INK_SOFT,
        line_width=3,
    )
)
p.add_layout(
    Label(
        x=xr1,
        y=0,
        text=X,
        x_offset=-50,
        y_offset=26,
        text_color=INK,
        text_font_size="42pt",
        text_font_style="italic",
        text_align="center",
        text_baseline="bottom",
    )
)
p.add_layout(
    Label(
        x=0,
        y=yr1,
        text=Y,
        x_offset=34,
        y_offset=-56,
        text_color=INK,
        text_font_size="42pt",
        text_font_style="italic",
        text_align="left",
        text_baseline="middle",
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "normal"
p.xgrid.ticker = p.xaxis.ticker
p.ygrid.ticker = p.yaxis.ticker
p.grid.grid_line_color = INK
p.grid.grid_line_alpha = 0.08
p.grid.grid_line_width = 2

# Save: interactive HTML, then a headless Chrome screenshot of it as the PNG
output_file(f"plot-{THEME}.html", title="line-function-cartesian · bokeh · anyplot.ai")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
