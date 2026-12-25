"""anyplot.ai
alluvial-basic: Basic Alluvial Diagram
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-06
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TIME_POINT = "Voting cycle"  # role: time_point
CATEGORY = "Party"  # role: category
NEXT_TIME_POINT = "Next voting cycle"  # role: extra
NEXT_CATEGORY = "Party at next cycle"  # role: extra
FLOW = "Voters (thousands)"  # role: flow
VALUE = "Party voters (thousands)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
# One row per band: the party in one cycle, the party in the next cycle, the voters who made that move,
# and all of the party's voters in the cycle the band leaves.
moves = pd.DataFrame(
    [
        ("2041", "Harbor", "2045", "Harbor", 280),
        ("2041", "Harbor", "2045", "Unaffiliated", 20),
        ("2041", "Meadow", "2045", "Meadow", 250),
        ("2041", "Meadow", "2045", "Summit", 30),
        ("2041", "Meadow", "2045", "Unaffiliated", 15),
        ("2041", "Summit", "2045", "Summit", 120),
        ("2041", "Summit", "2045", "Meadow", 25),
        ("2041", "Unaffiliated", "2045", "Unaffiliated", 80),
        ("2041", "Unaffiliated", "2045", "Harbor", 30),
        ("2041", "Unaffiliated", "2045", "Meadow", 20),
        ("2045", "Harbor", "2049", "Harbor", 260),
        ("2045", "Harbor", "2049", "Unaffiliated", 50),
        ("2045", "Meadow", "2049", "Meadow", 250),
        ("2045", "Meadow", "2049", "Summit", 45),
        ("2045", "Summit", "2049", "Summit", 120),
        ("2045", "Summit", "2049", "Meadow", 30),
        ("2045", "Unaffiliated", "2049", "Unaffiliated", 80),
        ("2045", "Unaffiliated", "2049", "Harbor", 25),
        ("2045", "Unaffiliated", "2049", "Summit", 10),
        ("2049", "Harbor", "2053", "Harbor", 250),
        ("2049", "Harbor", "2053", "Unaffiliated", 35),
        ("2049", "Meadow", "2053", "Meadow", 240),
        ("2049", "Meadow", "2053", "Summit", 40),
        ("2049", "Summit", "2053", "Summit", 135),
        ("2049", "Summit", "2053", "Meadow", 40),
        ("2049", "Unaffiliated", "2053", "Unaffiliated", 100),
        ("2049", "Unaffiliated", "2053", "Harbor", 20),
        ("2049", "Unaffiliated", "2053", "Meadow", 10),
    ],
    columns=[TIME_POINT, CATEGORY, NEXT_TIME_POINT, NEXT_CATEGORY, FLOW],
)
# A party's voters in a cycle are the sum of the bands that leave it, so blocks and bands always agree
df = moves.join(moves.groupby([TIME_POINT, CATEGORY])[FLOW].transform("sum").rename(VALUE))

# Plot: reads only df and the constants above
TITLE = "alluvial-basic · python · altair · anyplot.ai"

# Layout space: the drawing coordinates; the chart itself is fitted to 800 x 450 below
WIDTH, HEIGHT = 690, 350
NODE_WIDTH, NODE_GAP = 76, 7
TOP, BOTTOM, SIDE = 46, 14, 40
CURVE_POINTS = 30


def label_ink(fill):
    """Page-light or page-dark ink, whichever contrasts more with the block fill."""
    channels = [int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    dark_contrast = (lum + 0.05) / 0.0597  # against #1A1A17 (luminance 0.0097)
    light_contrast = 0.99 / (lum + 0.05)  # against #FAF8F1 (luminance 0.94)
    return "#1A1A17" if dark_contrast >= light_contrast else "#FAF8F1"


# A band needs both of its blocks and its flow; a row that misses one cannot be drawn
edges = df.dropna(subset=[TIME_POINT, CATEGORY, NEXT_TIME_POINT, NEXT_CATEGORY, FLOW])
time_points = list(dict.fromkeys([*edges[TIME_POINT], *edges[NEXT_TIME_POINT]]))
categories = list(dict.fromkeys([*edges[CATEGORY], *edges[NEXT_CATEGORY]]))
time_idx = {tp: i for i, tp in enumerate(time_points)}
n_cols = len(time_points)
col_x = [SIDE + i * (WIDTH - 2 * SIDE) / (n_cols - 1) for i in range(n_cols)]

# Block sizes: a block's value, or for a block with no value of its own (the last column) the larger of
# the flows that enter and leave it
edges = edges.assign(src_t=edges[TIME_POINT].map(time_idx), tgt_t=edges[NEXT_TIME_POINT].map(time_idx))
outflow = edges.groupby(["src_t", CATEGORY], sort=False)[FLOW].sum()
inflow = edges.groupby(["tgt_t", NEXT_CATEGORY], sort=False)[FLOW].sum()
inflow.index.names = outflow.index.names
values = edges.groupby(["src_t", CATEGORY], sort=False)[VALUE].max()
flow_sizes = pd.concat([outflow, inflow], axis=1).max(axis=1)
sizes = values.combine_first(flow_sizes).astype(float)
# The bands of a block share it in proportion to their flows and never run past its edges
out_share = pd.concat([sizes, outflow], axis=1).max(axis=1).to_dict()
in_share = pd.concat([sizes, inflow], axis=1).max(axis=1).to_dict()

# Stack the blocks of each column, with a gap between them; one scale for all columns
usable = (HEIGHT - TOP - BOTTOM) - NODE_GAP * (len(categories) - 1)
scale = usable / sizes.groupby(level=0).sum().max()
blocks = {}
for t in range(n_cols):
    y = TOP
    for cat in categories:
        size = sizes.get((t, cat), 0)
        if size > 0:
            blocks[(t, cat)] = {"y": y, "h": size * scale, "total": size}
            y += size * scale + NODE_GAP

nodes = pd.DataFrame(
    [
        {
            "party": cat,
            "year": time_points[t],
            "x": col_x[t] - NODE_WIDTH / 2,
            "x2": col_x[t] + NODE_WIDTH / 2,
            "y": b["y"],
            "y2": b["y"] + b["h"],
            "label_x": col_x[t],
            "label_y": b["y"] + b["h"] / 2,
            "total": b["total"],
            "ink": label_ink(IMPRINT_PALETTE[categories.index(cat) % len(IMPRINT_PALETTE)]),
        }
        for (t, cat), b in blocks.items()
    ]
)

# Bands: smoothstep ribbons from the right edge of one block to the left edge of the next
# Bands that leave a block are stacked by the height of the block they enter, and bands that enter a block by
# the height of the block they leave, so the bands of one block never cross each other
drawn = edges[(edges[FLOW] > 0)].copy()
drawn["src"] = list(zip(drawn["src_t"], drawn[CATEGORY], strict=True))
drawn["tgt"] = list(zip(drawn["tgt_t"], drawn[NEXT_CATEGORY], strict=True))
drawn = drawn[drawn["src"].isin(blocks) & drawn["tgt"].isin(blocks)]
drawn["tgt_y"] = drawn["tgt"].map(lambda k: blocks[k]["y"])
drawn["src_y"] = drawn["src"].map(lambda k: blocks[k]["y"])
drawn["h_src"] = [f / out_share[k] * blocks[k]["h"] for f, k in zip(drawn[FLOW], drawn["src"], strict=True)]
drawn["h_tgt"] = [f / in_share[k] * blocks[k]["h"] for f, k in zip(drawn[FLOW], drawn["tgt"], strict=True)]
out_order = drawn.sort_values(["src", "tgt_y"])
in_order = drawn.sort_values(["tgt", "src_y"])
drawn["s0"] = (
    out_order.groupby("src")["h_src"].cumsum() - out_order["h_src"] + out_order["src"].map(lambda k: blocks[k]["y"])
)
drawn["t0"] = (
    in_order.groupby("tgt")["h_tgt"].cumsum() - in_order["h_tgt"] + in_order["tgt"].map(lambda k: blocks[k]["y"])
)
steps = [k / (CURVE_POINTS - 1) for k in range(CURVE_POINTS)]
points = []
band_rows = zip(
    drawn["src"], drawn["tgt"], drawn["s0"], drawn["t0"], drawn["h_src"], drawn["h_tgt"], drawn[FLOW], strict=True
)
for i, (src, tgt, s0, t0, h_src, h_tgt, flow) in enumerate(band_rows):
    x0, x1 = col_x[src[0]] + NODE_WIDTH / 2, col_x[tgt[0]] - NODE_WIDTH / 2
    top_edge = [(x0 + u * (x1 - x0), s0 + u * u * (3 - 2 * u) * (t0 - s0)) for u in steps]
    bottom_edge = [(x0 + u * (x1 - x0), s0 + h_src + u * u * (3 - 2 * u) * (t0 + h_tgt - s0 - h_src)) for u in steps]
    for order, (x, y) in enumerate(top_edge + bottom_edge[::-1]):
        points.append(
            {
                "band": i,
                "party": src[1],
                "from_party": src[1],
                "from_year": time_points[src[0]],
                "to_party": tgt[1],
                "to_year": time_points[tgt[0]],
                "x": x,
                "y": y,
                "order": order,
                "voters": flow,
            }
        )
bands = pd.DataFrame(points)

headers = pd.DataFrame({"x": col_x, "y": TOP - 12, "year": time_points})

x_scale = alt.Scale(domain=[0, WIDTH], nice=False)
y_scale = alt.Scale(domain=[HEIGHT, 0], nice=False)

party_color = alt.Color(
    "party:N", title=CATEGORY, sort=None, scale=alt.Scale(domain=categories, range=IMPRINT_PALETTE), legend=None
)
block_tooltip = [
    alt.Tooltip("party:N", title=CATEGORY),
    alt.Tooltip("year:N", title=TIME_POINT),
    alt.Tooltip("total:Q", title=VALUE),
]

band_layer = (
    alt.Chart(bands)
    .mark_line(filled=True, opacity=0.5, strokeWidth=0)
    .encode(
        x=alt.X("x:Q", scale=x_scale, axis=None),
        y=alt.Y("y:Q", scale=y_scale, axis=None),
        color=party_color,
        detail="band:N",
        order="order:Q",
        tooltip=[
            alt.Tooltip("from_party:N", title=CATEGORY),
            alt.Tooltip("from_year:N", title=TIME_POINT),
            alt.Tooltip("to_party:N", title=NEXT_CATEGORY),
            alt.Tooltip("to_year:N", title=NEXT_TIME_POINT),
            alt.Tooltip("voters:Q", title=FLOW),
        ],
    )
)

node_layer = (
    alt.Chart(nodes)
    .mark_rect(stroke=INK_SOFT, strokeWidth=0.8)
    .encode(
        x=alt.X("x:Q", scale=x_scale),
        x2="x2:Q",
        y=alt.Y("y:Q", scale=y_scale),
        y2="y2:Q",
        color=party_color,
        tooltip=block_tooltip,
    )
)

label_layer = (
    alt.Chart(nodes)
    .mark_text(fontSize=10, fontWeight="bold", baseline="middle", align="center")
    .encode(
        x=alt.X("label_x:Q", scale=x_scale),
        y=alt.Y("label_y:Q", scale=y_scale),
        text="party:N",
        color=alt.Color("ink:N", scale=None),
        tooltip=block_tooltip,
    )
)

header_layer = (
    alt.Chart(headers)
    .mark_text(fontSize=13, fontWeight="bold", color=INK, baseline="bottom")
    .encode(x=alt.X("x:Q", scale=x_scale), y=alt.Y("y:Q", scale=y_scale), text="year:N")
)

# Style
chart = (
    alt.layer(band_layer, node_layer, label_layer, header_layer)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            TITLE,
            subtitle="Heights count voters in thousands",
            fontSize=16,
            subtitleFontSize=12,
            anchor="middle",
            color=INK,
            subtitleColor=INK_SOFT,
            offset=8,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) when the saved PNG misses the canonical landscape canvas
TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TARGET_W, TARGET_H):
    shrink = min(1, TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((round(img.width * shrink), round(img.height * shrink)), Image.LANCZOS)
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
