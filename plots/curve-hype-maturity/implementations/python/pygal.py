""" anyplot.ai
curve-hype-maturity: Technology Hype Curve with Maturity Phases
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-25
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential marks ramp: the year classes are ordered, so they take even steps of it
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"]
SHAPES = ["circle", "square", "diamond", "triangle"]  # one marker shape per year class, same order
PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"]
PHASE_LIMITS = [0.10, 0.29, 0.50, 0.76]  # limits between the five phases along the time axis
TIME_TITLE = "Time"
EXPECTATIONS_TITLE = "Expectations"
NOTE = "Positions are illustrative assessments"


def hype(t):
    """Expectations at time t: a narrow bell for the peak on top of a slow logistic rise."""
    return 0.2 + np.exp(-(((t - 0.19) / 0.075) ** 2)) + 0.48 / (1 + np.exp(-(t - 0.6) / 0.065))


# Columns: set these to your table's column names
TECHNOLOGY = "Technology"  # role: technology
POSITION = "Position"  # role: position
YEARS = "Years to plateau"  # role: years_to_plateau

# Data: replace this block with your own table, for example df = pd.read_csv("retail_hype.csv")
df = pd.DataFrame(
    [
        ("AI shopping agents", 0.055, "Over 10 years"),
        ("Virtual try-on", 0.145, "5 to 10 years"),
        ("Live shopping", 0.172, "2 to 5 years"),
        ("Generative product copy", 0.203, "2 to 5 years"),
        ("Cashierless stores", 0.232, "5 to 10 years"),
        ("Drone parcel delivery", 0.262, "Over 10 years"),
        ("Smart shopping carts", 0.335, "5 to 10 years"),
        ("Shelf-scanning robots", 0.445, "5 to 10 years"),
        ("Electronic shelf labels", 0.565, "2 to 5 years"),
        ("RFID item tagging", 0.645, "Under 2 years"),
        ("Dynamic pricing", 0.715, "2 to 5 years"),
        ("Self-checkout kiosks", 0.83, "Under 2 years"),
        ("Click and collect", 0.925, "Under 2 years"),
    ],
    columns=[TECHNOLOGY, POSITION, YEARS],
)

# Plot: reads only df and the constants above
WIDTH, HEIGHT = 3200, 1800
PLOT_W, PLOT_H = 2921, 1421  # px spanned by x 0..1 and the y range on this canvas, to size shapes in data units
FONT = 38  # technology labels
MARK = 22  # marker radius in px

grid = np.linspace(0, 1, 401)
curve = hype(grid)
y_top = float(curve.max()) * 1.18
px_x = 1 / PLOT_W  # data units per px on each axis
px_y = y_top / PLOT_H

# Each polygon is drawn as a small outline whose miter-joined stroke fills it: corners, circumradius (px), turn
SHAPE_GEOMETRY = {"square": (4, 13, 45), "diamond": (4, 13, 0), "triangle": (3, 15, 90)}
STROKE = {k: 2 * r * math.cos(math.pi / n) for k, (n, r, _) in SHAPE_GEOMETRY.items()}

data = df.dropna(subset=[POSITION]).sort_values(POSITION)
classes = YEAR_CLASSES + [c for c in data[YEARS].dropna().unique() if c not in YEAR_CLASSES]
steps = max(len(classes) - 1, 1)
class_colors = [ramp_color(SEQ_MARKS, i / steps) for i in range(len(classes))]
kinds = [SHAPES[i] if i < len(SHAPES) else SHAPES[0] for i in range(len(classes))]


def shape_points(kind, cx, cy):
    """Vertices of a marker shape around (cx, cy), closed at an edge midpoint; None ends the shape."""
    if kind not in SHAPE_GEOMETRY:  # a circle is a single dot
        return [(cx, cy), None]
    corners, radius, turn = SHAPE_GEOMETRY[kind]
    angles = np.radians(turn + 360 * np.arange(corners + 1) / corners)
    pts = [(cx + radius * math.cos(a) * px_x, cy + radius * math.sin(a) * px_y) for a in angles]
    start = ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
    return [start, *pts[1:], start, None]


# Labels next to their markers: left of a steep rise, right of a steep fall, above a crest, below a dip
height = hype(data[POSITION].to_numpy())
slope = np.gradient(curve, grid)
pixel_slope = np.interp(data[POSITION], grid, slope) * (px_x / px_y)
bend = np.interp(data[POSITION], grid, np.gradient(slope, grid))
gap = MARK + 14
labels = {"start": [], "middle": [], "end": []}
last_flat = None
for (name, x), y, s, c in zip(
    data[[TECHNOLOGY, POSITION]].itertuples(index=False), height, pixel_slope, bend, strict=True
):
    half_width = len(str(name)) * FONT * 0.29 * px_x
    if s > 0.25 and x - gap * px_x - 2 * half_width > 0:
        anchor, lx, ly = "end", x - gap * px_x, y + FONT * 0.45 * px_y
    elif s > 0.25:  # no room left of the rise: below and right, under the rising curve
        anchor, lx, ly = "start", x + gap * 0.7 * px_x, y - gap * 1.1 * px_y
    elif s < -0.5:  # only a steep fall: right of a gentle one lies the trough with its own markers
        anchor, lx, ly = "start", x + gap * px_x, y + FONT * 0.45 * px_y
    elif c > 0:  # in a dip: below, running away from the lowest point
        anchor = "end" if s < 0 else "start"
        lx, ly = x + (MARK if s < 0 else -MARK) * px_x, y - (gap + FONT * 0.4) * px_y
    else:  # on a crest or the plateau: above, or below when the previous label there would collide
        side = 1
        if last_flat and last_flat[1] == side and x - last_flat[0] < half_width + last_flat[2] + 20 * px_x:
            side = -side
        last_flat = (x, side, half_width)
        anchor, lx = "middle", x
        ly = y + side * (gap + FONT * 0.4) * px_y
        if lx - half_width < 0:
            anchor, lx = "start", x - MARK * px_x
        elif lx + half_width > 1:
            anchor, lx = "end", x + MARK * px_x
    labels[anchor].append({"value": (lx, ly), "formatter": lambda _, n=str(name): n})

# Legend in the free upper right: title, then one row per class with its shape
legend_x, legend_y = 0.79, y_top * 0.93
row_gap = FONT * 1.55 * px_y
labels["start"].append({"value": (legend_x - MARK * px_x, legend_y), "formatter": lambda _: YEARS})
labels["start"] += [
    {"value": (legend_x + (MARK + 16) * px_x, legend_y - (i + 1.05) * row_gap), "formatter": lambda _, n=cls: n}
    for i, cls in enumerate(classes)
]
# The note sits low and centered in the widest phase, so no phase limit runs into it
phase_bounds = list(pairwise([0, *PHASE_LIMITS, 1]))
note_lo, note_hi = max(phase_bounds, key=lambda b: b[1] - b[0])
labels["middle"].append({"value": ((note_lo + note_hi) / 2, 22 * px_y), "formatter": lambda _: NOTE})

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(INK_MUTED, INK, INK, INK, INK, *class_colors),  # phase lines, curve, three label series, classes
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=52,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=FONT,
    tooltip_font_size=36,
    stroke_opacity="1",
    opacity="1",
    stroke_width=3,
)

# Series order: 0 phase lines, 1 curve, 2-4 labels (start, middle, end anchor), 5-8 the four year classes.
# pygal scopes its own rules to the chart id, so the overrides need !important; pygal prints a value
# FONT px right of and 4/3 FONT below its point, which the label rules move back onto the point.
label_shift = f"transform: translate({-FONT}px, {-FONT * 4 / 3 + FONT * 0.35:.1f}px);"
chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=style,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 30px); }",
        "inline:.serie-0 .line { stroke-width: 3px !important; }",
        "inline:.serie-1 .line { stroke-width: 6px !important; }",
        f"inline:.serie-2 text.value {{ fill: {INK} !important; text-anchor: start; {label_shift} }}",
        f"inline:.serie-3 text.value {{ fill: {INK} !important; text-anchor: middle; {label_shift} }}",
        f"inline:.serie-4 text.value {{ fill: {INK} !important; text-anchor: end; {label_shift} }}",
        "inline:.serie-2 .dot, .serie-3 .dot, .serie-4 .dot { display: none; }",
        f"inline:.serie-6 .line {{ stroke-linejoin: miter; stroke-width: {STROKE['square']:.1f}px !important; }}",
        f"inline:.serie-7 .line {{ stroke-linejoin: miter; stroke-width: {STROKE['diamond']:.1f}px !important; }}",
        f"inline:.serie-8 .line {{ stroke-linejoin: miter; stroke-width: {STROKE['triangle']:.1f}px !important; }}",
    ],
    title="Hype Curve of Retail Technologies · curve-hype-maturity · python · pygal · anyplot.ai",
    x_title=TIME_TITLE,
    y_title=EXPECTATIONS_TITLE,
    show_legend=False,
    xrange=(0, 1),
    range=(0, y_top),
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    x_labels=[
        {"label": name, "value": (lo + hi) / 2}
        for name, lo, hi in zip(PHASES, [0, *PHASE_LIMITS], [*PHASE_LIMITS, 1], strict=True)
    ],
    margin=40,
    spacing=30,
    print_values=True,
    dots_size=MARK,
    stroke=False,
    allow_interruptions=True,
    js=[],
)

# Phase limits behind everything, then the curve, then the labels
chart.add("Phase limits", [p for x in PHASE_LIMITS for p in ((x, 0), (x, y_top), None)], stroke=True, show_dots=False)
chart.add("Hype curve", list(zip(grid, curve, strict=True)), stroke=True, show_dots=False)
for anchor in ["start", "middle", "end"]:
    chart.add(f"Labels ({anchor})", labels[anchor], dots_size=1)

# Markers centered on the curve, one series per year class with its own shape and ramp step
for i, (cls, kind) in enumerate(zip(classes, kinds, strict=True)):
    in_class = (data[YEARS] == cls).fillna(False).to_numpy(dtype=bool)
    polygon = kind in SHAPE_GEOMETRY
    dot = {"r": 0 if polygon else MARK}  # the circle class is pygal's own dot; polygons hide theirs
    points = []
    for name, x, y in zip(data[TECHNOLOGY][in_class], data[POSITION][in_class], height[in_class], strict=True):
        points += [{"value": p, "label": name, "node": dot} if p else None for p in shape_points(kind, x, y)]
    legend_row = shape_points(kind, legend_x, legend_y - (i + 1) * row_gap)
    points += [{"value": p, "label": cls, "node": dot} if p else None for p in legend_row]
    chart.add(cls, points, stroke=polygon, show_dots=not polygon, formatter=lambda _: "")

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
