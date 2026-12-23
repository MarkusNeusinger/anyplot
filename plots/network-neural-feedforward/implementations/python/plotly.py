""" anyplot.ai
network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
LINK = "rgba(26,26,23,0.22)" if THEME == "light" else "rgba(240,239,232,0.20)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_DRAWN = 10  # a wider layer shows half of these circles above and half below a vertical ellipsis
TYPE_COLORS = {"input": IMPRINT_PALETTE[0], "hidden": IMPRINT_PALETTE[1], "output": IMPRINT_PALETTE[2]}

# Columns: set these to your table's column names
LAYER_ORDER = "Layer order"  # role: layer_order
LAYER_NAME = "Layer"  # role: layer_name
LAYER_TYPE = "Layer type"  # role: layer_type
UNITS = "Units"  # role: units
ACTIVATION = "Activation"  # role: activation

# Data: replace this block with your own table, for example df = pd.read_csv("architecture.csv")
# A sepsis risk classifier: 24 vital signs and lab values in, three risk classes out
df = pd.DataFrame(
    {
        LAYER_ORDER: [1, 2, 3, 4, 5],
        LAYER_NAME: ["Clinical input", "Hidden 1", "Hidden 2", "Hidden 3", "Risk output"],
        LAYER_TYPE: ["input", "hidden", "hidden", "hidden", "output"],
        UNITS: [24, 64, 32, 8, 3],
        ACTIVATION: [None, "ReLU", "ReLU", "ReLU", "softmax"],
    }
)

# Plot: reads only df and the constants above
layers = df.sort_values(LAYER_ORDER).reset_index(drop=True)

# Vertical slots per layer: drawn circles, plus one slot for the ellipsis when the layer is cut
half = MAX_DRAWN // 2
columns = []
for i, row in layers.iterrows():
    n = int(row[UNITS]) if pd.notna(row[UNITS]) else 0
    cut = n > MAX_DRAWN
    slots = MAX_DRAWN + 1 if cut else n
    ys = (slots - 1) / 2 - np.arange(slots)
    circle_ys = np.delete(ys, half) if cut else ys
    units_text = f"{n:,} unit{'s' if n != 1 else ''}" if pd.notna(row[UNITS]) else "units unknown"
    columns.append({"x": i, "ys": circle_ys, "ellipsis": ys[half] if cut else None, "row": row, "units": units_text})
max_slots = max(len(c["ys"]) + (c["ellipsis"] is not None) for c in columns)

fig = go.Figure()

# Links: every drawn circle to every drawn circle of the next layer, one trace behind the circles
link_x, link_y = [], []
for left, right in zip(columns[:-1], columns[1:], strict=False):
    for y0 in left["ys"]:
        for y1 in right["ys"]:
            link_x += [left["x"], right["x"], None]
            link_y += [y0, y1, None]
fig.add_trace(
    go.Scatter(x=link_x, y=link_y, mode="lines", line=dict(color=LINK, width=0.9), hoverinfo="skip", showlegend=False)
)

# Circles: one trace per layer, legend entry once per layer type
shown = set()
for c in columns:
    row = c["row"]
    kind = str(row[LAYER_TYPE]).strip().lower()
    fig.add_trace(
        go.Scatter(
            x=[c["x"]] * len(c["ys"]),
            y=c["ys"],
            mode="markers",
            name=f"{kind.capitalize()} layer",
            legendgroup=kind,
            showlegend=kind not in shown,
            marker=dict(size=21, color=TYPE_COLORS.get(kind, INK_MUTED), line=dict(color=PAGE_BG, width=2)),
            hovertemplate=f"{row[LAYER_NAME]}<br>{c['units']}<extra></extra>",
        )
    )
    shown.add(kind)
    if c["ellipsis"] is not None:
        fig.add_annotation(
            x=c["x"], y=c["ellipsis"], text="⋮", showarrow=False, font=dict(size=24, color=INK_SOFT), yshift=1
        )

# Layer labels: name, true unit count and activation, on one baseline below the tallest column
label_y = -(max_slots - 1) / 2 - 0.9
for c in columns:
    row = c["row"]
    act = row[ACTIVATION]
    lines = [f"<b>{row[LAYER_NAME]}</b>", c["units"]]
    if pd.notna(act) and str(act).strip():
        lines.append(f"<i>{act}</i>")
    fig.add_annotation(
        x=c["x"],
        y=label_y,
        text="<br>".join(lines),
        showarrow=False,
        yanchor="top",
        align="center",
        font=dict(size=12, color=INK),
    )

title = "Sepsis Risk Classifier · network-neural-feedforward · python · plotly · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16
hidden_axis = dict(visible=False, showgrid=False, zeroline=False, fixedrange=True)
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=30, r=30, t=80, b=20),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    title=dict(text=title, font=dict(size=title_size, color=INK), x=0.5, xanchor="center", y=0.965),
    xaxis=dict(hidden_axis, range=[-0.5, len(columns) - 0.5]),
    yaxis=dict(hidden_axis, range=[label_y - 2.6, (max_slots - 1) / 2 + 0.6]),
    legend=dict(
        orientation="h",
        x=0.5,
        xanchor="center",
        y=1.02,
        yanchor="bottom",
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        font=dict(size=11, color=INK_SOFT),
    ),
    hoverlabel=dict(bgcolor=ELEVATED_BG, font=dict(color=INK)),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
