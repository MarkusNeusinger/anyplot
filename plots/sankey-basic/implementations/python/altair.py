"""anyplot.ai
sankey-basic: Basic Sankey Diagram
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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

# Imprint palette: all eight positions, one per source in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Instrument"  # role: source
TARGET = "Research field"  # role: target
VALUE = "Observing time (h)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
flows = [
    ("Optical camera", "Galaxies", 340),
    ("Optical camera", "Stars", 130),
    ("Optical camera", "Solar System", 90),
    ("Infrared camera", "Galaxies", 180),
    ("Infrared camera", "Exoplanets", 120),
    ("Infrared camera", "Stars", 75),
    ("Spectrograph", "Galaxies", 250),
    ("Spectrograph", "Exoplanets", 280),
    ("Spectrograph", "Stars", 250),
    ("Polarimeter", "Stars", 45),
    ("Polarimeter", "Solar System", 130),
]
df = pd.DataFrame(flows, columns=[SOURCE, TARGET, VALUE])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Layout space: a unit grid the scales stretch over the fitted view
layout_w = 620
layout_h = 320
node_width = 18
node_padding = 6
fill_ratio = 0.84  # leaves headroom so the last node never brushes the view edge
margin = 8
label_pad = 112  # room outside each node column for its label
curve_points = 40

sources = df[SOURCE].unique().tolist()
targets = df[TARGET].unique().tolist()
source_totals = df.groupby(SOURCE, sort=False)[VALUE].sum().to_dict()
target_totals = df.groupby(TARGET, sort=False)[VALUE].sum().to_dict()
total_flow = df[VALUE].sum()
available_height = layout_h - 2 * margin

# Stack each column of nodes top to bottom, vertically centered
positions = {}
for names, totals in ((sources, source_totals), (targets, target_totals)):
    heights = {n: totals[n] / total_flow * available_height * fill_ratio for n in names}
    stack_height = sum(heights.values()) + node_padding * (len(names) - 1)
    y = margin + (available_height - stack_height) / 2
    for n in names:
        positions[n] = {"y": y, "height": heights[n]}
        y += heights[n] + node_padding

source_colors = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(sources)}

# Node rectangles and labels; targets use the theme-adaptive neutral anchor
nodes_data = []
for name in sources + targets:
    is_source = name in source_totals
    totals_for = source_totals if is_source else target_totals
    pos = positions[name]
    nodes_data.append(
        {
            "name": name,
            "x": 0 if is_source else layout_w - node_width,
            "x2": node_width if is_source else layout_w,
            "y": pos["y"],
            "y2": pos["y"] + pos["height"],
            "color": source_colors[name] if is_source else INK,
            "label_x": -8 if is_source else layout_w + 8,
            "label_y": pos["y"] + pos["height"] / 2,
            "total_text": f"{totals_for[name]:,.0f} h",
            "total": source_totals[name] if is_source else target_totals[name],
            "side": "source" if is_source else "target",
        }
    )
nodes_df = pd.DataFrame(nodes_data)

# Smoothstep S-curve polygon for each flow band
source_offsets = {n: positions[n]["y"] for n in sources}
target_offsets = {n: positions[n]["y"] for n in targets}
x_start, x_end = node_width, layout_w - node_width

band_rows = []
for _, row in df.iterrows():
    src, tgt, val = row[SOURCE], row[TARGET], row[VALUE]
    src_h = val / source_totals[src] * positions[src]["height"]
    tgt_h = val / target_totals[tgt] * positions[tgt]["height"]
    s_top, t_top = source_offsets[src], target_offsets[tgt]
    source_offsets[src] += src_h
    target_offsets[tgt] += tgt_h

    ts = [i / (curve_points - 1) for i in range(curve_points)]
    top = [(x_start + t * (x_end - x_start), s_top + t * t * (3 - 2 * t) * (t_top - s_top)) for t in ts]
    bottom = [
        (x_start + t * (x_end - x_start), s_top + src_h + t * t * (3 - 2 * t) * (t_top + tgt_h - s_top - src_h))
        for t in reversed(ts)
    ]
    for order, (x, y) in enumerate(top + bottom):
        band_rows.append(
            {"flow_id": f"{src}-{tgt}", SOURCE: src, TARGET: tgt, VALUE: val, "x": x, "y": y, "order": order}
        )
flows_df = pd.DataFrame(band_rows)

x_scale = alt.Scale(domain=[-label_pad, layout_w + label_pad])
y_scale = alt.Scale(domain=[0, layout_h])

# Flow polygons colored by source; the whole filled area carries the tooltip
links_chart = (
    alt.Chart(flows_df)
    .mark_line(filled=True, opacity=0.55, strokeWidth=0)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=None),
        color=alt.Color(
            SOURCE.translate(ESCAPE),
            type="nominal",
            title=SOURCE,
            sort=None,
            scale=alt.Scale(domain=sources, range=list(source_colors.values())),
            legend=None,
        ),
        detail="flow_id:N",
        order="order:Q",
        tooltip=[
            alt.Tooltip(SOURCE.translate(ESCAPE), type="nominal", title=SOURCE),
            alt.Tooltip(TARGET.translate(ESCAPE), type="nominal", title=TARGET),
            alt.Tooltip(VALUE.translate(ESCAPE), type="quantitative", title=VALUE),
        ],
    )
)

nodes_chart = (
    alt.Chart(nodes_df)
    .mark_rect(stroke=INK_SOFT, strokeWidth=1.5)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=None),
        x2="x2:Q",
        y2="y2:Q",
        color=alt.Color("color:N", scale=None),
        opacity=alt.condition(alt.datum.side == "target", alt.value(0.8), alt.value(1.0)),
        tooltip=[alt.Tooltip("name:N", title="Node"), alt.Tooltip("total:Q", title=VALUE)],
    )
)

# Labels sit outside the node columns: the name in bold over the node total, sources left, targets right
label_layers = [
    alt.Chart(nodes_df[nodes_df["side"] == side])
    .mark_text(fontSize=size, fontWeight=weight, align=align, baseline="middle", dy=dy)
    .encode(
        x=alt.X("label_x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("label_y", type="quantitative", scale=y_scale, axis=None),
        text=field,
        color=alt.value(INK if field == "name:N" else INK_SOFT),
    )
    for side, align in (("source", "right"), ("target", "left"))
    for field, size, weight, dy in (("name:N", 13, "bold", -8), ("total_text:N", 12, "normal", 9))
]

chart = (
    alt.layer(links_chart, nodes_chart, *label_layers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text="sankey-basic · python · altair · anyplot.ai",
            subtitle="Observing Hours per Year from Instruments to Research Fields",
            fontSize=16,
            subtitleFontSize=13,
            anchor="middle",
            color=INK,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

# Save: PNG fitted to the exact 3200x1800 canvas, never cropped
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
