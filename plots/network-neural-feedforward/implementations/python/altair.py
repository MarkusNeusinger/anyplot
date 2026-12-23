""" anyplot.ai
network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
Library: altair 6.3.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per layer type in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_DRAWN = 10  # a layer wider than this shows half the circles above and half below an ellipsis

# Columns: set these to your table's column names
LAYER_ORDER = "Layer order"  # role: layer_order
LAYER_NAME = "Layer"  # role: layer_name
LAYER_TYPE = "Layer type"  # role: layer_type
UNITS = "Units"  # role: units
ACTIVATION = "Activation"  # role: activation

# Data: replace this block with your own table, for example df = pd.read_csv("layers.csv")
# A match-outcome classifier: 48 pre-match features of two football squads
# (form, shots, possession, rest days) predict home win, draw or away win.
df = pd.DataFrame(
    {
        LAYER_ORDER: [1, 2, 3, 4, 5],
        LAYER_NAME: ["Match features", "Hidden 1", "Hidden 2", "Hidden 3", "Outcome"],
        LAYER_TYPE: ["input", "hidden", "hidden", "hidden", "output"],
        UNITS: [48, 64, 32, 16, 3],
        ACTIVATION: [None, "ReLU", "ReLU", "ReLU", "softmax"],
    }
)

# Plot: reads only df and the constants above
layers = df.sort_values(LAYER_ORDER).reset_index(drop=True)
units = pd.to_numeric(layers[UNITS], errors="coerce").astype(float)
drawn = np.minimum(units, MAX_DRAWN)
truncated = units > MAX_DRAWN
half = MAX_DRAWN // 2

# Node positions: one column per layer, centered on y = 0; a truncated layer
# leaves one free slot in the middle for the ellipsis
node_rows = []
for i, layer in layers.iterrows():
    if pd.isna(drawn[i]):
        continue
    n = int(drawn[i])
    slots = np.delete(np.arange(n + 1), half) if truncated[i] else np.arange(n)
    y_pos = (slots.max() / 2) - slots
    # Unit numbers: the top circles are the first units, the bottom ones the last
    unit_ids = np.where(np.arange(n) < half, np.arange(n) + 1, units[i] - n + np.arange(n) + 1)
    for y, unit_id in zip(y_pos, unit_ids if truncated[i] else np.arange(n) + 1, strict=True):
        node_rows.append(
            {
                "x": i,
                "y": float(y),
                "layer": layer[LAYER_NAME],
                "type": layer[LAYER_TYPE],
                "unit": int(unit_id),
                "units": int(units[i]),
                "activation": layer[ACTIVATION] if pd.notna(layer[ACTIVATION]) else "none",
            }
        )
nodes = pd.DataFrame(node_rows)

# Links: every drawn unit to every drawn unit of the next layer, neighbors only
link_rows = []
for i in range(len(layers) - 1):
    left = nodes[nodes["x"] == i]
    right = nodes[nodes["x"] == i + 1]
    for y0 in left["y"]:
        for y1 in right["y"]:
            link_rows.append({"x": i, "y": y0, "x2": i + 1, "y2": y1})
links = pd.DataFrame(link_rows, columns=["x", "y", "x2", "y2"])

y_top = np.nanmax(drawn) / 2 + 0.5
ellipsis = pd.DataFrame({"x": np.flatnonzero(truncated), "y": 0.0})
labels = pd.DataFrame(
    {
        "x": np.arange(len(layers)),
        "name": layers[LAYER_NAME].astype(str),
        "detail": [
            (f"{int(u)} units" if pd.notna(u) else "units n/a") + (f" · {a}" if pd.notna(a) and a != "" else "")
            for u, a in zip(units, layers[ACTIVATION], strict=True)
        ],
        "y_name": y_top + 0.9,
        "y_detail": -y_top - 0.9,
    }
)

layer_types = list(dict.fromkeys(layers[LAYER_TYPE].astype(str)))
x_scale = alt.Scale(domain=[-0.45, len(layers) - 0.55], nice=False)
y_scale = alt.Scale(domain=[-y_top - 1.6, y_top + 1.6], nice=False)
x_enc = alt.X("x", type="quantitative", scale=x_scale, axis=None)
y_enc = alt.Y("y", type="quantitative", scale=y_scale, axis=None)

link_layer = (
    alt.Chart(links).mark_rule(strokeWidth=0.6, opacity=0.28, color=INK_SOFT).encode(x=x_enc, y=y_enc, x2="x2", y2="y2")
)

node_layer = (
    alt.Chart(nodes)
    .mark_circle(size=340, opacity=1, stroke=PAGE_BG, strokeWidth=2)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            "type",
            type="nominal",
            title=LAYER_TYPE,
            scale=alt.Scale(domain=layer_types, range=IMPRINT_PALETTE),
            legend=alt.Legend(orient="right", symbolSize=260, symbolStrokeWidth=0),
        ),
        tooltip=[
            alt.Tooltip("layer", title=LAYER_NAME),
            alt.Tooltip("unit", title="Unit"),
            alt.Tooltip("units", title=UNITS),
            alt.Tooltip("activation", title=ACTIVATION),
        ],
    )
)

ellipsis_layer = (
    alt.Chart(ellipsis)
    .mark_text(text="⋮", fontSize=30, fontWeight="bold", color=INK_SOFT, baseline="middle")
    .encode(x=x_enc, y=y_enc)
)

name_layer = (
    alt.Chart(labels)
    .mark_text(fontSize=14, fontWeight="bold", color=INK, baseline="middle")
    .encode(x=x_enc, y=alt.Y("y_name", type="quantitative", scale=y_scale, axis=None), text="name")
)

detail_layer = (
    alt.Chart(labels)
    .mark_text(fontSize=12, color=INK_SOFT, baseline="middle")
    .encode(x=x_enc, y=alt.Y("y_detail", type="quantitative", scale=y_scale, axis=None), text="detail")
)

title = "Match Outcome Classifier · network-neural-feedforward · python · altair · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

chart = (
    alt.layer(link_layer, node_layer, ellipsis_layer, name_layer, detail_layer)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_size, fontWeight="normal", anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=12,
        padding=10,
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
