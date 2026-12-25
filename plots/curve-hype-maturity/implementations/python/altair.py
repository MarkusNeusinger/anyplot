""" anyplot.ai
curve-hype-maturity: Technology Hype Curve with Maturity Phases
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-25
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

# Imprint sequential marks ramp: the year classes are ordered, so they take its steps
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"]
CLASS_SHAPES = ["circle", "square", "triangle-up", "diamond"]
PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"]
PHASE_LIMITS = [0.12, 0.29, 0.47, 0.72]  # limits between the five phases on the 0-1 time axis
NOTE = "Positions are illustrative assessments"


def expectation(t):
    """Hype curve: a narrow bell for the peak on top of a slow logistic rise to the plateau."""
    return 0.08 + 0.80 * np.exp(-(((t - 0.20) / 0.075) ** 2)) + 0.42 / (1 + np.exp(-(t - 0.58) / 0.075))


def ramp_color(stops, t):
    """Colour at position t of a (position, hex) ramp, blended linearly in sRGB."""
    pos = [p for p, _ in stops]
    rgb = np.array([[int(h[i : i + 2], 16) for i in (1, 3, 5)] for _, h in stops])
    return "#" + "".join(f"{round(np.interp(t, pos, rgb[:, k])):02X}" for k in range(3))


# Columns: set these to your table's column names
TECHNOLOGY = "Technology"  # role: technology
POSITION = "Position along the curve"  # role: position
YEARS = "Years to plateau"  # role: years_to_plateau

# Data: replace this block with your own table, for example df = pd.read_csv("hype.csv")
df = pd.DataFrame(
    {
        TECHNOLOGY: [
            "Robotic kitchen arms",
            "AI sewing pattern makers",
            "Home humanoid helpers",
            "Generative room design apps",
            "Smart glasses for crafting",
            "Countertop vertical farms",
            "Home resin 3D printing",
            "Camera bird feeders",
            "Interoperable smart plugs",
            "Robot lawn mowers",
            "Desktop laser engravers",
            "Home battery storage",
            "Robot vacuums",
            "Smart thermostats",
        ],
        POSITION: [0.040, 0.090, 0.145, 0.185, 0.225, 0.258, 0.330, 0.380, 0.435, 0.530, 0.600, 0.670, 0.800, 0.900],
        YEARS: [
            "Over 10 years",
            "5 to 10 years",
            "Over 10 years",
            "2 to 5 years",
            "5 to 10 years",
            "5 to 10 years",
            "2 to 5 years",
            "Under 2 years",
            "2 to 5 years",
            "2 to 5 years",
            "Under 2 years",
            "2 to 5 years",
            "Under 2 years",
            "Under 2 years",
        ],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
class_colors = [ramp_color(SEQ_MARKS, i / (len(YEAR_CLASSES) - 1)) for i in range(len(YEAR_CLASSES))]

t_grid = np.linspace(0, 1, 801)
curve_df = pd.DataFrame({"t": t_grid, "e": expectation(t_grid)})
y_top = curve_df["e"].max() * 1.14

points = df.dropna(subset=[POSITION]).reset_index(drop=True)
points["height"] = expectation(points[POSITION].to_numpy(dtype=float))
points["phase"] = [PHASES[i] for i in np.searchsorted(PHASE_LIMITS, points[POSITION].to_numpy(dtype=float))]

# Label layout in view pixels: each label takes the nearest free spot around its marker
VIEW_W, VIEW_H = 758, 376  # approximate plot area of the 800 x 450 chart
LABEL_SIZE, MARK_R = 11, 8
curve_px = np.column_stack([t_grid * VIEW_W, (1 - curve_df["e"].to_numpy() / y_top) * VIEW_H])
marks_px = np.column_stack(
    [points[POSITION].to_numpy(dtype=float) * VIEW_W, (1 - points["height"].to_numpy() / y_top) * VIEW_H]
)
blocked = [(VIEW_W - 118, 0, VIEW_W, 122), (VIEW_W - 180, VIEW_H - 26, VIEW_W, VIEW_H)]  # legend, note
leaders = []


def box_hits_segment(box, a, b):
    """Whether segment a-b passes through the rectangle box (x0, y0, x1, y1)."""
    s = np.linspace(0, 1, 40)[:, None]
    p = a + (b - a) * s
    return bool(np.any((p[:, 0] > box[0]) & (p[:, 0] < box[2]) & (p[:, 1] > box[1]) & (p[:, 1] < box[3])))


def turn(o, p, q):
    """Sign of the turn o -> p -> q (cross product)."""
    return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])


def segments_cross(a, b, c, d):
    """Whether segments a-b and c-d intersect."""
    return turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0


def box_near(box, q, pad):
    """Whether point q lies inside the rectangle box grown by pad."""
    return box[0] - pad < q[0] < box[2] + pad and box[1] - pad < q[1] < box[3] + pad


def crosses_curve(a, b):
    """Whether segment a-b passes from one side of the curve to the other."""
    p = a + (b - a) * np.linspace(0, 1, 40)[:, None]
    side = np.sign(p[:, 1] - np.interp(p[:, 0], curve_px[:, 0], curve_px[:, 1]))
    return bool(np.any(side != side[0]))


# Nearest spots first; a leader that crosses the curve only when no other spot is free
candidates = [
    (gap, a) for gap in range(6, 160, 8) for a in np.deg2rad([90, 60, 120, 30, 150, 0, 180, -30, 210, -60, 240, -90])
]
label_rows = []
for i, row in points.iterrows():
    m = marks_px[i]
    w, h = len(str(row[TECHNOLOGY])) * LABEL_SIZE * 0.5 + 8, LABEL_SIZE * 1.5
    chosen = None
    for strict, (gap, ang) in [(s, cand) for s in (True, False) for cand in candidates]:
        u = np.array([np.cos(ang), -np.sin(ang)])
        half = min(w / 2 / max(abs(u[0]), 1e-9), h / 2 / max(abs(u[1]), 1e-9))  # centre to box edge along u
        c = m + u * (MARK_R + gap + half)
        box = (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2)
        edge = m + u * (MARK_R + 1)
        start = m + u * (MARK_R + gap)
        inside = box[0] >= 0 and box[2] <= VIEW_W and box[1] >= 0 and box[3] <= VIEW_H
        if (
            not inside
            or (strict and crosses_curve(edge, start))
            or any(box_near(box, q, 5) for q in curve_px)
            or any(box_near(box, q, MARK_R + 2) for q in marks_px)
            or any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in blocked)
            or any(segments_cross(edge, start, a, b) for a, b in leaders)
            or any(
                np.linalg.norm(q - m) > 1 and box_hits_segment((*(q - MARK_R), *(q + MARK_R)), edge, start)
                for q in marks_px
            )
            or any(box_hits_segment(b, edge, start) for b in blocked)
        ):
            continue
        chosen = (c, box, edge, start, "left" if u[0] > 0.35 else "right" if u[0] < -0.35 else "center")
        break
    if chosen is None:
        continue
    c, box, edge, start, align = chosen
    blocked.append(box)
    leaders.append((edge, start))
    text_x = {"left": box[0] + 3, "right": box[2] - 3, "center": c[0]}[align]  # text starts at the leader's end
    label_rows.append(
        {
            TECHNOLOGY: row[TECHNOLOGY],
            "align": align,
            "lx": text_x / VIEW_W,
            "ly": (1 - c[1] / VIEW_H) * y_top,
            "ax": edge[0] / VIEW_W,
            "ay": (1 - edge[1] / VIEW_H) * y_top,
            "bx": start[0] / VIEW_W,
            "by": (1 - start[1] / VIEW_H) * y_top,
            "long": np.linalg.norm(start - edge) > 3,
        }
    )
labels = pd.DataFrame(label_rows)

x_scale = alt.Scale(domain=[0, 1], nice=False, zero=False)
y_scale = alt.Scale(domain=[0, y_top], nice=False)
centers = [(a + b) / 2 for a, b in zip([0, *PHASE_LIMITS], [*PHASE_LIMITS, 1], strict=True)]
phase_expr = (
    "{" + ", ".join(f"'{c:.4f}': '{p}'" for c, p in zip(centers, PHASES, strict=True)) + "}[format(datum.value, '.4f')]"
)

limits = (
    alt.Chart(pd.DataFrame({"t": PHASE_LIMITS}))
    .mark_rule(color=INK_MUTED, strokeWidth=1, opacity=0.7)
    .encode(x=alt.X("t", type="quantitative", scale=x_scale))
)

curve = (
    alt.Chart(curve_df)
    .mark_line(color=INK, strokeWidth=3.5)
    .encode(
        x=alt.X(
            "t",
            type="quantitative",
            scale=x_scale,
            title="Time",
            axis=alt.Axis(
                values=centers, labelExpr=phase_expr, ticks=False, grid=False, labelFontSize=13, labelPadding=8
            ),
        ),
        y=alt.Y(
            "e",
            type="quantitative",
            scale=y_scale,
            title="Expectations",
            axis=alt.Axis(labels=False, ticks=False, grid=False),
        ),
    )
)

leader_lines = (
    alt.Chart(labels[labels["long"]] if not labels.empty else labels)
    .mark_rule(color=INK_MUTED, strokeWidth=1)
    .encode(x="ax:Q", y="ay:Q", x2="bx:Q", y2="by:Q")
)

markers = (
    alt.Chart(points)
    .mark_point(filled=True, size=240, opacity=1, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=alt.X(POSITION.translate(ESCAPE), type="quantitative", scale=x_scale),
        y=alt.Y("height", type="quantitative", scale=y_scale),
        color=alt.Color(
            YEARS.translate(ESCAPE),
            type="ordinal",
            title=YEARS,
            scale=alt.Scale(domain=YEAR_CLASSES, range=class_colors),
            legend=alt.Legend(orient="top-right", symbolSize=200, padding=10, offset=6),
        ),
        shape=alt.Shape(
            YEARS.translate(ESCAPE),
            type="ordinal",
            title=YEARS,
            scale=alt.Scale(domain=YEAR_CLASSES, range=CLASS_SHAPES),
        ),
        tooltip=[
            alt.Tooltip(TECHNOLOGY.translate(ESCAPE), title=TECHNOLOGY),
            alt.Tooltip("phase", title="Phase"),
            alt.Tooltip(YEARS.translate(ESCAPE), title=YEARS),
        ],
    )
)

label_text = [
    alt.Chart(labels)
    .transform_filter(alt.datum.align == align)
    .mark_text(fontSize=LABEL_SIZE, color=INK, align=align, baseline="middle")
    .encode(x="lx:Q", y="ly:Q", text=alt.Text(TECHNOLOGY.translate(ESCAPE), type="nominal"))
    for align in ("left", "center", "right")
]

note = (
    alt.Chart(pd.DataFrame({"t": [0.995], "e": [y_top * 0.02], "text": [NOTE]}))
    .mark_text(fontSize=10, fontStyle="italic", color=INK_MUTED, align="right", baseline="bottom")
    .encode(x="t:Q", y="e:Q", text="text:N")
)

title = "Hype Curve of Home and Hobby Tech · curve-hype-maturity · python · altair · anyplot.ai"
chart = (
    alt.layer(limits, curve, leader_lines, markers, *label_text, note)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=round(16 * 67 / len(title)), fontWeight="bold", anchor="start"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        domainWidth=1.2,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=12,
        titleFontWeight="normal",
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        cornerRadius=4,
    )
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
