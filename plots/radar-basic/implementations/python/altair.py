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

# Constants
MAX_VAL = 10  # the shared value scale runs from 0 at the center to this at the rim
RING_LEVELS = [2, 4, 6, 8, 10]  # gridline rings

# Columns: set these to your table's column names
SKILL = "Attribute"  # role: category
SCORES = ["Winter apple", "Summer apple"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        SKILL: ["Crisp", "Juicy", "Sour", "Sweet", "Mealy"],
        "Winter apple": [8.6, 7.7, 6.9, 4.3, 0.6],
        "Summer apple": [3.4, 5.2, 2.1, 8.4, 5.1],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
skills = list(dict.fromkeys(df[SKILL]))
n = len(skills)
angle = {s: np.pi / 2 - 2 * np.pi * i / n for i, s in enumerate(skills)}
people = list(SCORES)
EMPLOYEE, SCORE = "Variety", "Mean intensity"  # names of the long-format columns built here

# Polar to Cartesian: one row per skill and series, on its skill's spoke at score / MAX_VAL
long = df.melt(id_vars=SKILL, value_vars=SCORES, var_name=EMPLOYEE, value_name=SCORE)
marks = long.assign(
    x=long[SKILL].map(angle).pipe(np.cos) * long[SCORE] / MAX_VAL,
    y=long[SKILL].map(angle).pipe(np.sin) * long[SCORE] / MAX_VAL,
    order=range(len(long)),
)

# Grid rings: one closed polygon per level through the same spokes
rings = pd.DataFrame({"level": np.repeat(RING_LEVELS, n), "order": np.tile(np.arange(n), len(RING_LEVELS))})
ring_angle = np.array(list(angle.values()))[rings["order"]]
rings["x"] = rings["level"] / MAX_VAL * np.cos(ring_angle)
rings["y"] = rings["level"] / MAX_VAL * np.sin(ring_angle)

# Spokes and outer labels share the spoke angles
spokes = pd.DataFrame({"label": skills, "a": list(angle.values())})
spokes = spokes.assign(
    x2=np.cos(spokes["a"]), y2=np.sin(spokes["a"]), lx=1.24 * np.cos(spokes["a"]), ly=1.24 * np.sin(spokes["a"])
)
spokes["x"] = spokes["y"] = 0.0

# Ring values on the vertical line through the gap between the two lower spokes, where the
# ring edge is horizontal: each label hangs directly below its own ring
# The label box slides along its ring edge, and sits above or below it, to the nearest spot
# (closest to the axis) where no polygon outline passes through it.
half_gap = np.pi / n
outline_pts = []
for _, grp in marks.groupby(EMPLOYEE, sort=False):
    gx, gy = grp["x"].to_numpy(), grp["y"].to_numpy()
    for t in np.linspace(0, 1, 400):
        outline_pts.append(np.c_[gx + t * (np.roll(gx, -1) - gx), gy + t * (np.roll(gy, -1) - gy)])
outline_pts = np.vstack(outline_pts)
ring_rows = []
for lv in RING_LEVELS:
    ring_y = -lv / MAX_VAL * np.cos(half_gap)
    box_w, box_h, pad = 0.035 * len(str(lv)) + 0.02, 0.10, 0.025
    span = lv / MAX_VAL * np.sin(half_gap) - box_w
    best = None
    for dx in np.linspace(0, 0.85 * span, 60):
        for sx in (1, -1):
            for below in (True, False):
                cx = sx * dx
                y0, y1 = (ring_y - box_h, ring_y) if below else (ring_y, ring_y + box_h)
                hit = (
                    (np.abs(outline_pts[:, 0] - cx) < box_w / 2 + pad)
                    & (outline_pts[:, 1] > y0 - pad)
                    & (outline_pts[:, 1] < y1 + pad)
                ).any()
                if not hit and best is None:
                    best = (cx, below)
        if best is not None:
            break
    cx, below = best if best is not None else (0.0, True)
    ring_rows.append({"x": cx, "y": ring_y, "label": str(lv), "base": "top" if below else "bottom"})
ring_labels = pd.DataFrame(ring_rows)

# Equal x and y domains in a square view keep the grid circular; the margin leaves
# room for the widest outer label.
# The fit view is about 1.1x wider than tall once the title takes its height, so the
# x domain is widened by the same factor to give both axes equal pixels per unit.
VIEW_ASPECT = 1.105
domain_y = [-1.2, 1.4]
domain_x = [-1.3 * VIEW_ASPECT, 1.3 * VIEW_ASPECT]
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

color_scale = alt.Scale(domain=people, range=IMPRINT_PALETTE)
legend = alt.Legend(
    titleFontSize=22,
    titleFontWeight="bold",
    labelFontSize=20,
    symbolSize=300,
    symbolStrokeWidth=4,
    symbolOpacity=1.0,
    orient="bottom",
    direction="horizontal",
    columns=2,
    offset=10,
)
legend_color = alt.Color(
    EMPLOYEE.translate(ESCAPE), type="nominal", title=EMPLOYEE, sort=None, scale=color_scale, legend=legend
)
selection = alt.selection_point(fields=[EMPLOYEE])

# Translucent filled polygons, closed by joining the last point back to the first
fills = (
    alt.Chart(marks)
    .mark_line(interpolate="linear-closed", fillOpacity=0.25, filled=True, strokeWidth=0)
    .encode(
        x=x_enc,
        y=y_enc,
        order="order:O",
        fill=alt.Fill(EMPLOYEE.translate(ESCAPE), type="nominal", title=EMPLOYEE, scale=color_scale, legend=legend),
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
        detail=EMPLOYEE.translate(ESCAPE) + ":N",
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
        color=alt.Color(EMPLOYEE.translate(ESCAPE), type="nominal", scale=color_scale, legend=None),
        opacity=alt.condition(selection, alt.value(1.0), alt.value(0.10)),
        tooltip=[
            alt.Tooltip(EMPLOYEE.translate(ESCAPE), type="nominal", title=EMPLOYEE),
            alt.Tooltip(SKILL.translate(ESCAPE), type="nominal", title=SKILL),
            alt.Tooltip(SCORE.translate(ESCAPE), type="quantitative", title=SCORE),
        ],
    )
    .add_params(selection)
)

axis_labels = (
    alt.Chart(spokes)
    .mark_text(fontSize=23, fontWeight="bold", color=INK)
    .encode(x=alt.X("lx:Q", scale=x_scale, axis=None), y=alt.Y("ly:Q", scale=y_scale, axis=None), text="label:N")
)

ring_text = alt.layer(
    *[
        alt.Chart(ring_labels[ring_labels["base"] == side])
        .mark_text(fontSize=19, align="center", baseline=side, dy=3 if side == "top" else -3, color=INK_MUTED)
        .encode(x=x_enc, y=y_enc, text="label:N")
        for side in ("top", "bottom")
    ]
)

chart = (
    alt.layer(grid_lines, spoke_lines, fills, outlines, points, axis_labels, ring_text)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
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
