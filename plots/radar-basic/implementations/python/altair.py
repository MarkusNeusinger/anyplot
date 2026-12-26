"""anyplot.ai
radar-basic: Basic Radar Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import importlib
import os
import sys


# Prevent this file (altair.py) from shadowing the installed altair package
_here = os.path.realpath(os.path.dirname(__file__))
sys.path = [p for p in sys.path if not (p and os.path.realpath(p) == _here)]
del _here

alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")
Image = importlib.import_module("PIL.Image")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
ATTRIBUTE = "Attribute"  # role: category
SERIES = ["Winter apple", "Summer apple"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("panel.csv")
# Mean intensity a tasting panel gave each attribute, on a scale from 0 to 10
df = pd.DataFrame(
    {
        ATTRIBUTE: ["Crisp", "Juicy", "Sour", "Sweet", "Mealy"],
        "Winter apple": [8.6, 7.7, 6.9, 4.3, 0.6],
        "Summer apple": [3.4, 5.2, 2.1, 8.4, 5.1],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
VARIETY, INTENSITY = "Variety", "Mean intensity"  # names of the long-format columns built here
attributes = list(dict.fromkeys(df[ATTRIBUTE]))
n = len(attributes)
# Spokes run clockwise from the top, in the order of the table
angle = {a: np.pi / 2 - 2 * np.pi * i / n for i, a in enumerate(attributes)}

# The shared value scale runs from 0 at the center to the next round step above the data's maximum
top_raw = np.nanmax(df[SERIES].to_numpy(dtype=float))
step_raw = top_raw / 5
magnitude = 10 ** np.floor(np.log10(step_raw))
step = magnitude * next(m for m in (1, 2, 2.5, 5, 10) if m >= step_raw / magnitude - 1e-9)
MAX_VAL = np.ceil(top_raw / step - 1e-9) * step
RING_LEVELS = list(np.arange(step, MAX_VAL + step / 2, step))

# Polar to Cartesian: one row per attribute and series, on its attribute's spoke at value / MAX_VAL
long = df.melt(id_vars=ATTRIBUTE, value_vars=SERIES, var_name=VARIETY, value_name=INTENSITY)
marks = long.assign(
    x=long[ATTRIBUTE].map(angle).pipe(np.cos) * long[INTENSITY] / MAX_VAL,
    y=long[ATTRIBUTE].map(angle).pipe(np.sin) * long[INTENSITY] / MAX_VAL,
    order=range(len(long)),
)

# Grid rings: one closed polygon per level through the same spokes
rings = pd.DataFrame({"level": np.repeat(RING_LEVELS, n), "order": np.tile(np.arange(n), len(RING_LEVELS))})
ring_angle = np.array(list(angle.values()))[rings["order"]]
rings["x"] = rings["level"] / MAX_VAL * np.cos(ring_angle)
rings["y"] = rings["level"] / MAX_VAL * np.sin(ring_angle)

# Spokes and outer labels share the spoke angles
LABEL_R = 1.17  # attribute names stand just outside the last ring
spokes = pd.DataFrame({"label": attributes, "a": list(angle.values())})
spokes = spokes.assign(
    x2=np.cos(spokes["a"]), y2=np.sin(spokes["a"]), lx=LABEL_R * np.cos(spokes["a"]), ly=LABEL_R * np.sin(spokes["a"])
)
spokes["x"] = spokes["y"] = 0.0

# Ring values stand in the gap between two neighbouring spokes (the one after the middle attribute), where
# each ring is a straight edge. On every ring the label goes to the spot of that edge farthest from every
# polygon outline, just outside the ring (away from the center).
gap = (n + 1) // 2
va, vb = (np.array([np.cos(a), np.sin(a)]) for a in (list(angle.values())[gap - 1], list(angle.values())[gap]))
outward = (va + vb) / np.linalg.norm(va + vb)
edges = []  # all polygon outline segments, one closed polygon per series
for _, grp in marks.groupby(VARIETY, sort=False):
    pts = grp[["x", "y"]].dropna().to_numpy()
    edges += [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
p0, p1 = np.array([e[0] for e in edges]), np.array([e[1] for e in edges])


def outline_distance(pt):
    """Shortest distance from the point to any polygon outline."""
    d = p1 - p0
    t = np.clip(((pt - p0) * d).sum(axis=1) / (d * d).sum(axis=1), 0, 1)
    return np.linalg.norm(p0 + t[:, None] * d - pt, axis=1).min()


LABEL_GAP = 0.075  # distance of a ring value from its ring, in the units of the rim at 1
ring_pts = []
for lv in RING_LEVELS:
    a, b = va * lv / MAX_VAL, vb * lv / MAX_VAL
    spots = [a + (b - a) * s + outward * LABEL_GAP for s in np.linspace(0.18, 0.82, 65)]
    ring_pts.append(max(spots, key=outline_distance))
ring_labels = pd.DataFrame(
    {"x": [q[0] for q in ring_pts], "y": [q[1] for q in ring_pts], "label": [f"{lv:g}" for lv in RING_LEVELS]}
)

# Equal x and y units per pixel keep the grid regular: the x domain is the y domain times the view's aspect.
VIEW_W, VIEW_H = 580, 370
DOMAIN_Y = [-1.02, 1.3]  # the web's lowest corner sits above the center by less than its top corner
half_x = (DOMAIN_Y[1] - DOMAIN_Y[0]) / 2 * VIEW_W / VIEW_H
x_scale = alt.Scale(domain=[-half_x, half_x])
y_scale = alt.Scale(domain=DOMAIN_Y)
x_enc = alt.X("x:Q", axis=None, scale=x_scale)
y_enc = alt.Y("y:Q", axis=None, scale=y_scale)

grid_lines = (
    alt.Chart(rings)
    .mark_line(strokeWidth=1.5, color=INK_SOFT, opacity=0.3, interpolate="linear-closed")
    .encode(x=x_enc, y=y_enc, detail="level:N", order="order:O")
)

spoke_lines = (
    alt.Chart(spokes)
    .mark_rule(strokeWidth=1, color=INK_SOFT, opacity=0.25)
    .encode(x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q")
)

LEGEND_X = (VIEW_W - 340) / 2  # centers the one-row legend below the web
color_scale = alt.Scale(domain=SERIES, range=IMPRINT_PALETTE)
legend = alt.Legend(
    titleFontSize=22,
    titleFontWeight="bold",
    labelFontSize=20,
    symbolSize=300,
    symbolStrokeWidth=4,
    symbolOpacity=1.0,
    orient="none",
    legendX=LEGEND_X,
    legendY=VIEW_H + 20,
    direction="horizontal",
    titleAnchor="middle",
    columns=len(SERIES),
)
legend_color = alt.Color(
    VARIETY.translate(ESCAPE), type="nominal", title=VARIETY, sort=None, scale=color_scale, legend=legend
)
selection = alt.selection_point(fields=[VARIETY])

# Translucent filled polygons, closed by joining the last point back to the first
fills = (
    alt.Chart(marks)
    .mark_line(interpolate="linear-closed", fillOpacity=0.25, filled=True, strokeWidth=0)
    .encode(
        x=x_enc,
        y=y_enc,
        order="order:O",
        fill=alt.Fill(VARIETY.translate(ESCAPE), type="nominal", title=VARIETY, scale=color_scale, legend=legend),
    )
)

# Polygon outlines: click a series to highlight it (dims the other)
outlines = (
    alt.Chart(marks)
    .mark_line(strokeWidth=3.5, interpolate="linear-closed")
    .encode(
        x=x_enc,
        y=y_enc,
        color=legend_color,
        detail=VARIETY.translate(ESCAPE) + ":N",
        order="order:O",
        opacity=alt.condition(selection, alt.value(1.0), alt.value(0.15)),
    )
)

# Vertex markers with hover tooltips; clicking one selects its series
points = (
    alt.Chart(marks)
    .mark_point(filled=True, size=350)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(VARIETY.translate(ESCAPE), type="nominal", scale=color_scale, legend=None),
        opacity=alt.condition(selection, alt.value(1.0), alt.value(0.10)),
        tooltip=[
            alt.Tooltip(VARIETY.translate(ESCAPE), type="nominal", title=VARIETY),
            alt.Tooltip(ATTRIBUTE.translate(ESCAPE), type="nominal", title=ATTRIBUTE),
            alt.Tooltip(INTENSITY.translate(ESCAPE), type="quantitative", title=INTENSITY),
        ],
    )
    .add_params(selection)
)

axis_labels = (
    alt.Chart(spokes)
    .mark_text(fontSize=23, fontWeight="bold", color=INK)
    .encode(x=alt.X("lx:Q", scale=x_scale, axis=None), y=alt.Y("ly:Q", scale=y_scale, axis=None), text="label:N")
)

ring_text = (
    alt.Chart(ring_labels)
    .mark_text(fontSize=19, align="center", baseline="middle", color=INK_MUTED)
    .encode(x=x_enc, y=y_enc, text="label:N")
)

chart = (
    alt.layer(grid_lines, spoke_lines, fills, outlines, points, axis_labels, ring_text)
    .properties(
        width=VIEW_W,
        height=VIEW_H,
        padding={"left": 10, "right": 10, "top": 10, "bottom": 50},
        background=PAGE_BG,
        title=alt.Title(
            text="radar-basic · python · altair · anyplot.ai",
            subtitle="Taste of two apple varieties, mean panel intensity from 0 to 10",
            fontSize=29,
            subtitleFontSize=21,
            color=INK,
            subtitleColor=INK_SOFT,
            fontWeight="bold",
            offset=16,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=16, cornerRadius=4
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad-only to the canonical (2400, 2400) target, never crop
TARGET = (2400, 2400)
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != TARGET:
    canvas = Image.new("RGB", TARGET, PAGE_BG)
    canvas.paste(img, ((TARGET[0] - img.width) // 2, (TARGET[1] - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
