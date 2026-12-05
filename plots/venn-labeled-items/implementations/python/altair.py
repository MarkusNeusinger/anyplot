"""anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import importlib
import math
import os
import sys


# Drop script dir from sys.path so `altair` package resolves, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
pd = importlib.import_module("pandas")
PILImage = importlib.import_module("PIL.Image")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per circle in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the standard three-circle Venn layout, as (direction in degrees, distance in circle radii)
# from the diagram centre to the middle of each zone. Circle A sits lower left, B lower right, C on top.
ZONE_LAYOUT = {
    "A": (210, 1.10),
    "B": (330, 1.10),
    "C": (90, 1.10),
    "AB": (270, 0.75),
    "AC": (150, 0.75),
    "BC": (30, 0.75),
    "ABC": (90, 0.0),
    "outside": (270, 1.55),
}
CANVAS = 600  # square canvas, in chart units (scale_factor 4 gives 2400 px)
PADDING = 10
RADIUS = 140.0
LINE_HEIGHT = 18.0

# Columns: set these to your table's column names; each circle column is named after its circle
ITEM = "Item"  # role: item
CIRCLE_A = "Overhyped"  # role: circle_a
CIRCLE_B = "Actually Useful"  # role: circle_b
CIRCLE_C = "Secretly Loved"  # role: circle_c

# Data: replace this block with your own table, for example df = pd.read_csv("items.csv").
# One row per item, one boolean column per circle: whether the item belongs to it.
_items = [
    ("NFTs", "A"),
    ("Metaverse", "A"),
    ("Spreadsheets", "B"),
    ("USB Hubs", "B"),
    ("Bubble Wrap", "C"),
    ("Karaoke", "C"),
    ("ChatGPT", "AB"),
    ("Smartphones", "AB"),
    ("Vinyl Records", "AC"),
    ("Avocado Toast", "AC"),
    ("Google Maps", "BC"),
    ("Crocs", "BC"),
    ("Sourdough", "ABC"),
    ("Coffee", "ABC"),
]
df = pd.DataFrame(
    {
        ITEM: [name for name, _ in _items],
        CIRCLE_A: ["A" in zone for _, zone in _items],
        CIRCLE_B: ["B" in zone for _, zone in _items],
        CIRCLE_C: ["C" in zone for _, zone in _items],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
view_w = CANVAS - 2 * PADDING
view_h = view_w - 60  # the title block takes about 60 units of the height
circle_cols = [CIRCLE_A, CIRCLE_B, CIRCLE_C]
circles = pd.DataFrame({"name": circle_cols})
n_circles = len(circles)

# Circle centres on a ring around the origin: first circle lower left, second lower right, last on top.
# Category names sit outside, in the direction facing away from the diagram centre.
offset = RADIUS / math.sqrt(3)
angles = [210 + 120 * i for i in range(n_circles)]
label_angles = [225, 315] + [90 + 120 * (i - 2) for i in range(2, n_circles)]
circles["x"] = [offset * math.cos(math.radians(a)) for a in angles]
circles["y"] = [offset * math.sin(math.radians(a)) for a in angles]
circles["color"] = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n_circles)]
circles["label_x"] = [
    c + (RADIUS + 10) * math.cos(math.radians(a)) for c, a in zip(circles["x"], label_angles, strict=False)
]
circles["label_y"] = [
    c + (RADIUS + 10) * math.sin(math.radians(a)) for c, a in zip(circles["y"], label_angles, strict=False)
]
circles["label_align"] = [
    "right" if math.cos(math.radians(a)) < -0.1 else "left" if math.cos(math.radians(a)) > 0.1 else "center"
    for a in label_angles
]
circles["label_base"] = ["top" if math.sin(math.radians(a)) < 0 else "bottom" for a in label_angles]

# Item positions: stacked around the middle of their zone, in the order of df
member = df[circle_cols].fillna(False).astype(bool)
zones = member.apply(lambda r: "".join(chr(65 + i) for i, on in enumerate(r) if on), axis=1)
rows = []
for zone, group in df.groupby(zones, sort=False):
    angle, dist = ZONE_LAYOUT.get(zone, ZONE_LAYOUT["outside"])
    zone_x = dist * RADIUS * math.cos(math.radians(angle))
    zone_y = dist * RADIUS * math.sin(math.radians(angle))
    n = len(group)
    for idx, item in enumerate(group[ITEM]):
        rows.append({ITEM: item, "x": zone_x, "y": zone_y + ((n - 1) / 2 - idx) * LINE_HEIGHT})
items = pd.DataFrame(rows, columns=[ITEM, "x", "y"])

# Centre the diagram, category names included, in the space below the title
drop = 0.25 * RADIUS
for frame, cols in ((circles, ["y", "label_y"]), (items, ["y"])):
    for col in cols:
        frame[col] = frame[col] - drop

# Data units equal chart units; a Vega circle symbol has the diameter sqrt(size), so size = (2 * RADIUS) squared
circle_size = (2 * RADIUS) ** 2
x_scale = alt.Scale(domain=[-view_w / 2, view_w / 2])
y_scale = alt.Scale(domain=[-view_h / 2, view_h / 2])
x_enc = alt.X("x:Q", scale=x_scale, axis=None)
y_enc = alt.Y("y:Q", scale=y_scale, axis=None)

filled_circles = (
    alt.Chart(circles)
    .mark_point(shape="circle", filled=True, opacity=0.30, strokeWidth=0)
    .encode(x=x_enc, y=y_enc, color=alt.Color("color:N", scale=None, legend=None), size=alt.value(circle_size))
)

outline_circles = (
    alt.Chart(circles)
    .mark_point(shape="circle", filled=False, strokeWidth=2.5, opacity=0.85)
    .encode(x=x_enc, y=y_enc, stroke=alt.Color("color:N", scale=None, legend=None), size=alt.value(circle_size))
)

# Category names sit outside their circle, on the side facing away from the diagram centre
category_labels = []
for _, circ in circles.iterrows():
    category_labels.append(
        alt.Chart(pd.DataFrame([{"x": circ["label_x"], "y": circ["label_y"]}]))
        .mark_text(
            text=circ["name"],
            fontSize=15,
            fontWeight="bold",
            fontStyle="italic",
            font="serif",
            color=circ["color"],
            align=circ["label_align"],
            baseline=circ["label_base"],
        )
        .encode(x=x_enc, y=y_enc)
    )

item_labels = (
    alt.Chart(items)
    .mark_text(fontSize=12, color=INK, fontWeight="normal")
    .encode(x=x_enc, y=y_enc, text=alt.Text(ITEM.translate(ESCAPE), type="nominal"))
)

chart = (
    alt.layer(filled_circles, outline_circles, *category_labels, item_labels)
    .properties(
        width=CANVAS,
        height=CANVAS,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=PADDING,
        background=PAGE_BG,
        title=alt.Title(
            text="Pop Culture Vibes · venn-labeled-items · python · altair · anyplot.ai",
            subtitle="An opinionated three-circle taxonomy",
            fontSize=16,
            subtitleFontSize=12,
            color=INK,
            subtitleColor=INK_SOFT,
            anchor="middle",
            font="serif",
            subtitleFont="serif",
            subtitleFontStyle="italic",
            offset=10,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit-to-canvas block: pad a shortfall with PAGE_BG, scale an overshoot down, never crop
TW, TH = 2400, 2400
_img = PILImage.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), PILImage.LANCZOS)
    _canvas = PILImage.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
