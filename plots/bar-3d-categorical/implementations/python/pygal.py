"""anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per treatment, in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
VARIETY = "Crop variety"  # role: x_category
TREATMENT = "Fertilizer treatment"  # role: y_category
YIELD = "Yield (kg / hectare)"  # role: value

# Data: crop yield across five wheat varieties and four fertilizer treatments
varieties = ["Aster", "Borealis", "Crocus", "Delphi", "Ember"]
yields = {
    "Control": [2850, 3120, 2640, 3380, 2970],
    "Nitrogen+": [3540, 3820, 3290, 4050, 3650],
    "Phosphorus+": [3180, 3460, 2980, 3720, 3310],
    "NPK Blend": [3920, 4210, 3680, 4480, 4020],
}
df = pd.DataFrame(
    [
        {VARIETY: variety, TREATMENT: treatment, YIELD: value}
        for treatment, values in yields.items()
        for variety, value in zip(varieties, values, strict=True)
    ]
)

# Plot
table = df.pivot_table(index=VARIETY, columns=TREATMENT, values=YIELD, sort=False)
n_var, n_trt = table.shape
axis_top = -(-df[YIELD].max() // 1000) * 1000  # value axis ends at the next full 1000

# Oblique projection: x to the right, treatment rows receding up and to the right
PITCH = 1.4  # screen distance between varieties
HALF_W, HALF_D = 0.42, 0.3  # half width and half depth of a bar (depth in row units)
SHIFT_X, SHIFT_Y = 0.7, 0.62  # screen shift per row of depth
SCALE = 1.7 / axis_top  # screen height per unit of yield
HATCH = 0.011  # spacing of the vertical strokes that fill a face


def project(x, z, v):
    return (x + PITCH / 2 + SHIFT_X * (z + 0.5), v * SCALE + SHIFT_Y * (z + 0.5))


def box_faces(i, j, v):
    x0, x1 = i * PITCH - HALF_W, i * PITCH + HALF_W
    z0, z1 = j - HALF_D, j + HALF_D
    corners = {
        "front": [(x0, z0, 0), (x1, z0, 0), (x1, z0, v), (x0, z0, v)],
        "top": [(x0, z0, v), (x1, z0, v), (x1, z1, v), (x0, z1, v)],
        "side": [(x1, z0, 0), (x1, z1, 0), (x1, z1, v), (x1, z0, v)],
    }
    return {name: [project(*c) for c in pts] for name, pts in corners.items()}


def span_at(poly, x):
    """The (low, high) screen heights of a convex polygon along the vertical line at x."""
    ys = [
        ya + (yb - ya) * (x - xa) / (xb - xa)
        for (xa, ya), (xb, yb) in zip(poly, poly[1:] + poly[:1], strict=True)
        if xa != xb and min(xa, xb) <= x <= max(xa, xb)
    ]
    return (min(ys), max(ys)) if ys else None


def inside(poly, p):
    """True when p lies inside the convex polygon."""
    side = [
        (xb - xa) * (p[1] - ya) - (yb - ya) * (p[0] - xa)
        for (xa, ya), (xb, yb) in zip(poly, poly[1:] + poly[:1], strict=True)
    ]
    return all(s > 1e-9 for s in side) or all(s < -1e-9 for s in side)


bars = [{"i": i, "j": j, "faces": box_faces(i, j, table.iloc[i, j])} for j in range(n_trt) for i in range(n_var)]
for bar in bars:  # nearer bars: lower row, or the same row and further right
    bar["nearer"] = [o for o in bars if o["j"] < bar["j"] or (o["j"] == bar["j"] and o["i"] > bar["i"])]


def hidden(p, others):
    return any(inside(face, p) for o in others for face in o["faces"].values())


def visible_runs(a, b, others, steps=60):
    """The parts of the segment a-b not covered by the faces of `others`, as point pairs."""
    pts = [(a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps) for k in range(steps + 1)]
    runs, start = [], None
    for k in range(steps):
        mid = ((pts[k][0] + pts[k + 1][0]) / 2, (pts[k][1] + pts[k + 1][1]) / 2)
        if hidden(mid, others):
            if start is not None:
                runs.append((pts[start], pts[k]))
                start = None
        elif start is None:
            start = k
    if start is not None:
        runs.append((pts[start], pts[steps]))
    return runs


def paths(runs):
    """Flatten point pairs into one pygal XY series with a gap between pairs."""
    out = []
    for a, b in runs:
        out += [a, b, (None, None)]
    return out


def shade(color, amount):
    """Blend a hex colour toward white (amount > 0) or black (amount < 0)."""
    target = 255 if amount > 0 else 0
    rgb = [int(color[k : k + 2], 16) for k in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (target - c) * abs(amount)):02X}" for c in rgb)


# Base planes: floor cells and the two back walls, hidden where a bar stands in front
x_lo, x_hi = -PITCH / 2, (n_var - 0.5) * PITCH
z_lo, z_hi = -0.5, n_trt - 0.5
grid_lines = [((x_lo + k * PITCH, z_lo, 0), (x_lo + k * PITCH, z_hi, 0)) for k in range(n_var + 1)]
grid_lines += [((x_lo, z_lo + k, 0), (x_hi, z_lo + k, 0)) for k in range(n_trt + 1)]
for tick in range(1000, int(axis_top) + 1, 1000):
    grid_lines += [((x_lo, z_lo, tick), (x_lo, z_hi, tick)), ((x_lo, z_hi, tick), (x_hi, z_hi, tick))]
grid_lines += [((x_lo, z_lo, 0), (x_lo, z_lo, axis_top)), ((x_lo, z_hi, 0), (x_lo, z_hi, axis_top))]
grid_runs = []
for a, b in grid_lines:
    grid_runs += visible_runs(project(*a), project(*b), bars)

# Faces are filled with vertical strokes, each cut where nearer bars cover it
face_tone = {"front": 0.0, "top": 0.35, "side": -0.3}
face_runs = {(j, name): [] for j in range(n_trt) for name in face_tone}
edge_runs = []
for bar in bars:
    for name, poly in bar["faces"].items():
        xs = [p[0] for p in poly]
        k = int(min(xs) / HATCH) + 1
        while k * HATCH < max(xs):
            x = k * HATCH
            k += 1
            span = span_at(poly, x)
            if span is None:
                continue
            cuts = sorted(s for o in bar["nearer"] for f in o["faces"].values() if (s := span_at(f, x)) is not None)
            lo = span[0]
            for c_lo, c_hi in cuts:
                if c_lo > lo:
                    face_runs[(bar["j"], name)].append(((x, lo), (x, min(c_lo, span[1]))))
                lo = max(lo, c_hi)
                if lo >= span[1]:
                    break
            if lo < span[1]:
                face_runs[(bar["j"], name)].append(((x, lo), (x, span[1])))
        for a, b in zip(poly, poly[1:] + poly[:1], strict=True):
            edge_runs += visible_runs(a, b, bar["nearer"], steps=40)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(INK_MUTED,)
    + tuple(shade(c, t) for c in IMPRINT_PALETTE[:n_trt] for t in face_tone.values())
    + (PAGE_BG, INK),
    title_font_size=52,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    value_label_font_size=44,
    value_label_colors=(INK,) * 15,
    value_colors=(INK,) * 15,
    stroke_width=2.5,
)

title = "Crop Yield by Variety & Treatment · bar-3d-categorical · python · pygal · anyplot.ai"

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title,
    x_title=VARIETY,
    y_title=YIELD,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=n_trt,
    show_x_guides=False,
    show_y_guides=False,
    show_dots=False,
    allow_interruptions=True,
    print_labels=True,
    xrange=(0, x_hi + PITCH / 2 + SHIFT_X * n_trt + 1.3),
    range=(-0.05, axis_top * SCALE + SHIFT_Y * n_trt + 0.1),
    margin=40,
)
chart.x_labels = [{"value": (i + 0.5) * PITCH, "label": v} for i, v in enumerate(table.index)]
chart.y_labels = [{"value": t * SCALE, "label": f"{t:,}"} for t in range(0, int(axis_top) + 1, 1000)]

chart.add(None, paths(grid_runs), stroke_style={"width": 2})
for j, treatment in enumerate(table.columns):
    for k, name in enumerate(face_tone):
        title_of = str(treatment) if k == 0 else None
        chart.add(title_of, paths(face_runs[(j, name)]), stroke_style={"width": 4.5, "linecap": "butt"})
chart.add(None, paths(edge_runs), stroke_style={"width": 3})
depth_labels = [
    {"value": project(x_hi + 0.15, j, 0), "label": str(t), "node": {"r": 0}} for j, t in enumerate(table.columns)
]
depth_labels.append({"value": (project(x_hi + 1.0, -0.5, 0)[0], 0.02), "label": TREATMENT, "node": {"r": 0}})
chart.add(None, depth_labels, stroke=False, show_dots=True, dots_size=0.1)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
