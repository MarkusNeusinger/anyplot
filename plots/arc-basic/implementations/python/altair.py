"""anyplot.ai
arc-basic: Basic Arc Diagram
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import importlib
import os
import sys

from PIL import Image


# Drop script directory from sys.path so the `altair` package resolves, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (lines on the page), as (position, hex) stops, low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
ARC_RISE = 0.42  # arc height per node of distance, in node-spacing units
POINTS_PER_ARC = 60

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
EDGE_ENDS = [SOURCE, TARGET]
WEIGHT = "Interaction strength"  # role: weights

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv").
# Nodes sit on the line in the order they first appear in the table.
df = pd.DataFrame(
    {
        SOURCE: [
            "Mara", "Tobias", "Mara", "Wren", "Odell", "Isolde", "Mara", "Corin",
            "Petra", "Mara", "Tobias", "Wren", "Odell", "Silas", "Linnea",
        ],
        TARGET: [
            "Tobias", "Wren", "Odell", "Isolde", "Corin", "Petra", "Silas", "Linnea",
            "Garrick", "Garrick", "Corin", "Odell", "Silas", "Linnea", "Garrick",
        ],
        WEIGHT: [3, 2, 2, 1, 2, 1, 1, 1, 2, 1, 2, 3, 2, 1, 2],
    }
)  # fmt: skip

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
NODE, POS, EDGE, PAIR, ARC_X, ARC_Y, STEP = "node", "pos", "edge", "pair", "x", "y", "step"

names = list(dict.fromkeys(np.ravel(df[EDGE_ENDS].to_numpy())))
position = {name: i for i, name in enumerate(names)}
nodes_df = pd.DataFrame({NODE: names, POS: range(len(names)), ARC_Y: 0.0})

# Each edge is a half ellipse above the line; its height grows with the distance between its nodes
angles = np.linspace(0, np.pi, POINTS_PER_ARC)
arc_rows = []
for edge_id, (src, dst, weight) in enumerate(df[[*EDGE_ENDS, WEIGHT]].itertuples(index=False)):
    a, b = sorted((position[src], position[dst]))
    arc_rows.append(
        pd.DataFrame(
            {
                EDGE: edge_id,
                PAIR: f"{src}–{dst}",
                WEIGHT: weight,
                STEP: range(POINTS_PER_ARC),
                ARC_X: (a + b) / 2 - (b - a) / 2 * np.cos(angles),
                ARC_Y: ARC_RISE * (b - a) * np.sin(angles),
            }
        )
    )
arcs_df = pd.concat(arc_rows, ignore_index=True)

top = arcs_df[ARC_Y].max()
x_scale = alt.Scale(domain=[-0.5, len(names) - 0.5])
y_scale = alt.Scale(domain=[-top * 0.3, top * 1.04])

w_lo, w_hi = df[WEIGHT].min(), df[WEIGHT].max()
weight_colors = alt.Scale(
    domain=[w_lo + p * (w_hi - w_lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
)

hover = alt.selection_point(on="pointerover", empty=False, fields=[EDGE])

arcs = (
    alt.Chart(arcs_df)
    .mark_line()
    .encode(
        x=alt.X(ARC_X, type="quantitative", axis=None, scale=x_scale),
        y=alt.Y(ARC_Y, type="quantitative", axis=None, scale=y_scale),
        order=alt.Order(STEP, type="quantitative"),
        detail=alt.Detail(EDGE, type="nominal"),
        strokeWidth=alt.StrokeWidth(
            WEIGHT.translate(ESCAPE), type="quantitative", scale=alt.Scale(range=[1.5, 5]), legend=None
        ),
        strokeOpacity=alt.condition(
            hover,
            alt.value(0.95),
            alt.StrokeOpacity(
                WEIGHT.translate(ESCAPE), type="quantitative", scale=alt.Scale(range=[1.0, 0.85]), legend=None
            ),
        ),
        color=alt.Color(
            WEIGHT.translate(ESCAPE),
            type="quantitative",
            title=WEIGHT,
            scale=weight_colors,
            legend=alt.Legend(
                orient="none",
                legendX=270,
                legendY=330,
                direction="horizontal",
                titleFontSize=12,
                labelFontSize=11,
                values=sorted(df[WEIGHT].unique().tolist()),
                symbolType="stroke",
                symbolStrokeWidth=4,
                gradientLength=200,
                offset=4,
            ),
        ),
        tooltip=[
            alt.Tooltip(PAIR, type="nominal", title="Connection"),
            alt.Tooltip(WEIGHT.translate(ESCAPE), type="quantitative", title=WEIGHT),
        ],
    )
    .add_params(hover)
)

node_points = (
    alt.Chart(nodes_df)
    .mark_circle(size=260, fill=IMPRINT_PALETTE[3], stroke=INK, strokeWidth=2)
    .encode(
        x=alt.X(POS, type="quantitative", axis=None, scale=x_scale),
        y=alt.Y(ARC_Y, type="quantitative", axis=None, scale=y_scale),
        tooltip=[alt.Tooltip(NODE, type="nominal", title="Node")],
    )
)

node_labels = (
    alt.Chart(nodes_df)
    .mark_text(dy=24, fontSize=15, fontWeight="bold", color=INK)
    .encode(x=alt.X(POS, type="quantitative"), y=alt.Y(ARC_Y, type="quantitative"), text=alt.Text(NODE, type="nominal"))
)

chart = (
    alt.layer(arcs, node_points, node_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("arc-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle", offset=10, color=INK),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=INK_SOFT, titleColor=INK, labelColor=INK_SOFT, padding=8, cornerRadius=4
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
