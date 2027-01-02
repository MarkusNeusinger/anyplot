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
SCORES = ["Winter apple", "Summer apple"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        ATTRIBUTE: ["Crisp", "Juicy", "Sour", "Sweet", "Mealy"],
        "Winter apple": [8.6, 7.7, 6.9, 4.3, 0.6],
        "Summer apple": [3.4, 5.2, 2.1, 8.4, 5.1],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
VARIETY, SCORE = "Variety", "Mean intensity"  # names of the long-format columns built here
attributes = list(dict.fromkeys(df[ATTRIBUTE]))
n = len(attributes)
# Clockwise from the top: the first spoke points up, the next ones follow to the right
angle = {s: np.pi / 2 - 2 * np.pi * i / n for i, s in enumerate(attributes)}

# Rings: five regular steps; the outer ring is the data maximum rounded up to a whole step
top = float(df[SCORES].max().max())
raw_step = top / 5
magnitude = 10 ** np.floor(np.log10(raw_step))
step = min(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
MAX_VAL = float(np.ceil(top / step) * step)
RING_LEVELS = [float(step * k) for k in range(1, int(round(MAX_VAL / step)) + 1)]

# Polar to Cartesian: one row per attribute and series, on its spoke at score / MAX_VAL
long = df.melt(id_vars=ATTRIBUTE, value_vars=SCORES, var_name=VARIETY, value_name=SCORE)
marks = long.assign(
    x=long[ATTRIBUTE].map(angle).pipe(np.cos) * long[SCORE] / MAX_VAL,
    y=long[ATTRIBUTE].map(angle).pipe(np.sin) * long[SCORE] / MAX_VAL,
    order=range(len(long)),
)

# Grid rings: one closed polygon per level through the same spokes
rings = pd.DataFrame({"level": np.repeat(RING_LEVELS, n), "order": np.tile(np.arange(n), len(RING_LEVELS))})
ring_angle = np.array(list(angle.values()))[rings["order"]]
rings["x"] = rings["level"] / MAX_VAL * np.cos(ring_angle)
rings["y"] = rings["level"] / MAX_VAL * np.sin(ring_angle)

# Attribute names stand just outside the last ring, aligned away from the web
spokes = pd.DataFrame({"label": attributes, "a": list(angle.values())})
spokes = spokes.assign(
    x2=np.cos(spokes["a"]),
    y2=np.sin(spokes["a"]),
    lx=1.07 * np.cos(spokes["a"]),
    ly=1.07 * np.sin(spokes["a"]),
    side=np.select([np.cos(spokes["a"]) > 0.3, np.cos(spokes["a"]) < -0.3], ["left", "right"], "center"),
    base=np.where(np.sin(spokes["a"]) > 0.3, "bottom", np.where(np.sin(spokes["a"]) < -0.3, "top", "middle")),
)
spokes["x"] = spokes["y"] = 0.0


def seg_dist(p, a, b):
    """Distance from point p to the segment a-b."""
    t = np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1)
    return np.linalg.norm(p - (a + t * (b - a)))


# Ring values sit on the ring edge midway between two spokes, in the gap where both
# outlines stay farthest from every value
gap_angle = [angle[attributes[i]] - np.pi / n for i in range(n)]
outlines_xy = [g[["x", "y"]].to_numpy() for _, g in marks.groupby(VARIETY)]


def gap_clearance(a):
    points = [lv / MAX_VAL * np.cos(np.pi / n) * np.array([np.cos(a), np.sin(a)]) for lv in RING_LEVELS]
    return min(seg_dist(q, o[i], o[(i + 1) % n]) for q in points for o in outlines_xy for i in range(n))


best_gap = max(gap_angle, key=gap_clearance)
ring_labels = pd.DataFrame(
    {
        "x": [lv / MAX_VAL * np.cos(np.pi / n) * np.cos(best_gap) for lv in RING_LEVELS],
        "y": [lv / MAX_VAL * np.cos(np.pi / n) * np.sin(best_gap) for lv in RING_LEVELS],
        "label": [f"{lv:g}" for lv in RING_LEVELS],
    }
)

# A fixed plot area keeps the web true: the same pixels per unit across and upwards
PLOT_W, PLOT_H = 576, 462
domain_y = [-1.12, 1.36]
domain_x = [-1.24 * PLOT_W / PLOT_H, 1.24 * PLOT_W / PLOT_H]
x_scale = alt.Scale(domain=domain_x)
y_scale = alt.Scale(domain=domain_y)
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

# One centered row below the web: its width follows the title and the entry names
legend_w = 14 + 12 * len(VARIETY) + 36 * len(SCORES) + 10 * sum(len(s) for s in SCORES)
color_scale = alt.Scale(domain=SCORES, range=IMPRINT_PALETTE)
legend = alt.Legend(
    titleFontSize=22,
    titleFontWeight="bold",
    labelFontSize=20,
    symbolSize=300,
    symbolStrokeWidth=4,
    symbolOpacity=1.0,
    orient="none",
    direction="horizontal",
    titleOrient="left",
    legendX=(PLOT_W - legend_w) / 2,
    legendY=PLOT_H + 6,
    padding=8,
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
            alt.Tooltip(SCORE.translate(ESCAPE), type="quantitative", title=SCORE),
        ],
    )
    .add_params(selection)
)

# Mark text alignment is fixed per layer, so the names come in one layer per side
label_layers = [
    alt.Chart(group)
    .mark_text(fontSize=23, fontWeight="bold", color=INK, align=side, baseline=base)
    .encode(x=alt.X("lx:Q", scale=x_scale, axis=None), y=alt.Y("ly:Q", scale=y_scale, axis=None), text="label:N")
    for (side, base), group in spokes.groupby(["side", "base"])
]

# The page-colored outline keeps the ring line from running through the digits
ring_halo = (
    alt.Chart(ring_labels)
    .mark_text(fontSize=18, align="center", baseline="middle", color=PAGE_BG, stroke=PAGE_BG, strokeWidth=6)
    .encode(x=x_enc, y=y_enc, text="label:N")
)
ring_text = (
    alt.Chart(ring_labels)
    .mark_text(fontSize=18, align="center", baseline="middle", color=INK_MUTED)
    .encode(x=x_enc, y=y_enc, text="label:N")
)

chart = (
    alt.layer(grid_lines, spoke_lines, ring_halo, fills, outlines, points, *label_layers, ring_text)
    .properties(
        width=PLOT_W,
        height=PLOT_H,
        padding={"left": 12, "right": 12, "top": 10, "bottom": 8},
        background=PAGE_BG,
        title=alt.Title(
            text="radar-basic · python · altair · anyplot.ai",
            subtitle="Taste of two apple varieties, mean panel intensity from 0 to 10",
            fontSize=29,
            subtitleFontSize=17,
            color=INK,
            subtitleColor=INK_SOFT,
            fontWeight="bold",
            offset=16,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, cornerRadius=4)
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
