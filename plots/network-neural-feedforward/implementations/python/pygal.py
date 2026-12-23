""" anyplot.ai
network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the first three positions color the three layer types
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
LAYER_TYPE_COLORS = {"input": IMPRINT_PALETTE[0], "hidden": IMPRINT_PALETTE[1], "output": IMPRINT_PALETTE[2]}
MAX_DRAWN = 9  # a layer with more units shows this many slots: circles above and below an ellipsis
SLOT_HEIGHT = 1.0  # vertical distance between two drawn circles

# Columns: set these to your table's column names
LAYER_ORDER = "Layer order"  # role: layer_order
LAYER_NAME = "Layer"  # role: layer_name
LAYER_TYPE = "Layer type"  # role: layer_type
UNITS = "Units"  # role: units
ACTIVATION = "Activation"  # role: activation

# Data: replace this block with your own table, for example df = pd.read_csv("architecture.csv")
df = pd.DataFrame(
    {
        LAYER_ORDER: [1, 2, 3, 4, 5],
        LAYER_NAME: ["Input", "Hidden 1", "Hidden 2", "Hidden 3", "Output"],
        LAYER_TYPE: ["input", "hidden", "hidden", "hidden", "output"],
        UNITS: [12, 64, 32, 8, 4],
        ACTIVATION: [None, "ReLU", "ReLU", "ReLU", "softmax"],
    }
)

# Plot: reads only df and the constants above
layers = df.sort_values(LAYER_ORDER).reset_index(drop=True)
side = (MAX_DRAWN - 1) // 2  # circles drawn above and below the ellipsis of a wide layer

# Drawn circles per layer, top to bottom, with their unit numbers, plus the ellipsis where units are elided
columns = []
for i, layer in layers.iterrows():
    units = int(layer[UNITS]) if pd.notna(layer[UNITS]) else 0  # a layer without a unit count draws no circles
    slots = min(units, MAX_DRAWN)
    top = (slots - 1) / 2 * SLOT_HEIGHT
    ys = [top - j * SLOT_HEIGHT for j in range(slots)]
    numbers = list(range(1, slots + 1))
    gap = None
    if units > MAX_DRAWN:
        gap = ys[side]
        ys = ys[:side] + ys[side + 1 :]
        numbers = numbers[:side] + list(range(units - side + 1, units + 1))
    activation = layer[ACTIVATION]
    detail = (f"{units:,} units" if units else "units unknown") + (
        f" · {activation}" if pd.notna(activation) and str(activation) else ""
    )
    columns.append({"x": i + 1, "ys": ys, "numbers": numbers, "gap": gap, "layer": layer, "detail": detail})

# Links: every drawn circle to every drawn circle of the next layer only
links = []
for left, right in zip(columns[:-1], columns[1:], strict=False):
    for y0 in left["ys"]:
        for y1 in right["ys"]:
            links += [(left["x"], y0), (right["x"], y1), None]

half_span = (min(int(layers[UNITS].max()), MAX_DRAWN) - 1) / 2 * SLOT_HEIGHT
name_y = half_span + 1.35 * SLOT_HEIGHT
detail_y = name_y - 0.5 * SLOT_HEIGHT

# Layer types keep their Imprint color; a type outside input, hidden and output takes the muted anchor
types = list(dict.fromkeys(layers[LAYER_TYPE]))
type_colors = {t: LAYER_TYPE_COLORS.get(str(t).lower(), INK_MUTED) for t in types}

title = "Parcel Delay Classifier · network-neural-feedforward · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=PAGE_BG,
    major_guide_stroke_color=PAGE_BG,
    # series order: links, one per layer type, ellipsis, layer names, layer details
    colors=(INK_MUTED, *type_colors.values(), INK_MUTED, INK, INK_SOFT),
    title_font_size=max(44, round(66 * min(1.0, 67 / len(title)))),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=1,  # pygal shifts printed labels right and down by this many pixels
    value_label_font_size=46,
    tooltip_font_size=36,
    opacity="1",
    opacity_hover="1",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    allow_interruptions=True,
    xrange=(0.5, len(columns) + 0.5),
    range=(-half_span - 0.7 * SLOT_HEIGHT, name_y + 0.5 * SLOT_HEIGHT),
    legend_at_bottom=True,
    legend_at_bottom_columns=len(types) + 2,
    legend_box_size=36,
    margin_top=40,
    margin_bottom=50,
    margin_left=60,
    margin_right=60,
    spacing=30,
    print_labels=True,
    # Links stay thin and light behind the circles; layer labels center on their column
    css=(
        "file://style.css",
        "file://graph.css",
        "inline:.serie-0 .line { stroke-opacity: 0.35 } .text-overlay text.label { text-anchor: middle }"
        f" .text-overlay .serie-{len(types) + 2} text {{ fill: {INK} !important; font-weight: bold }}"
        f" .text-overlay .serie-{len(types) + 3} text {{ fill: {INK_SOFT} !important }}",
    ),
)

# Links behind the circles
chart.add("Connections (weights)", links, show_dots=False, stroke_style={"width": 2})

# Circles, one series per layer type
for layer_type in type_colors:
    points = [
        {"value": (col["x"], y), "formatter": lambda _, n=col["layer"][LAYER_NAME], k=k: f"{n} · unit {k}"}
        for col in columns
        if str(col["layer"][LAYER_TYPE]) == str(layer_type)
        for y, k in zip(col["ys"], col["numbers"], strict=True)
    ]
    chart.add(f"{str(layer_type).capitalize()} layer", points, stroke=False, dots_size=38)

# Vertical ellipsis where a layer has more units than drawn circles
dots = [
    (col["x"], col["gap"] + k * 0.22 * SLOT_HEIGHT) for col in columns if col["gap"] is not None for k in (-1, 0, 1)
]
chart.add("Units not drawn", dots, stroke=False, dots_size=9)

# Layer labels above each column: the name, then the true unit count and the activation
chart.add(
    None,
    [{"value": (c["x"], name_y), "label": str(c["layer"][LAYER_NAME])} for c in columns],
    stroke=False,
    dots_size=0,
)
chart.add(None, [{"value": (c["x"], detail_y), "label": c["detail"]} for c in columns], stroke=False, dots_size=0)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
