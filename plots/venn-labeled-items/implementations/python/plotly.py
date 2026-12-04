""" anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: plotly 7.1.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RADIUS = 1.0  # three equal circles, unit radius
CENTER_DIST = 0.72  # distance of each circle center from the diagram center
SERIF = "Georgia, 'Times New Roman', serif"

# Columns: set these to your table's column names
ITEM = "Item"  # role: item
CIRCLE_A = "Overhyped"  # role: circle_a
CIRCLE_B = "Actually Useful"  # role: circle_b
CIRCLE_C = "Secretly Loved"  # role: circle_c

# Data: replace this block with your own table, for example df = pd.read_csv("items.csv")
# Editorial Chartgeist-style commentary on tech and culture; True means the item belongs to the circle.
df = pd.DataFrame(
    [
        ("NFTs", True, False, False),
        ("Crypto Bros", True, False, False),
        ("Metaverse", True, False, False),
        ("Google Maps", False, True, False),
        ("VS Code", False, True, False),
        ("Dishwasher", False, True, False),
        ("ABBA", False, False, True),
        ("Slippers", False, False, True),
        ("Crocs", False, False, True),
        ("ChatGPT", True, True, False),
        ("Slack", True, True, False),
        ("Vinyl Records", True, False, True),
        ("Board Games", False, True, True),
        ("Sourdough", True, True, True),
        ("Beige Walls", False, False, False),
    ],
    columns=[ITEM, CIRCLE_A, CIRCLE_B, CIRCLE_C],
)

# Plot: reads only df and the constants above
circle_names = [CIRCLE_A, CIRCLE_B, CIRCLE_C]
angles = np.pi / 2 + np.arange(3) * 2 * np.pi / 3
cx = CENTER_DIST * np.cos(angles)
cy = CENTER_DIST * np.sin(angles)

# Axis ranges fitted to the circles, the category names and the outside corner, with equal px per unit
MARGIN = {"l": 40, "r": 40, "t": 70, "b": 40}
CANVAS = 600
plot_w, plot_h = CANVAS - MARGIN["l"] - MARGIN["r"], CANVAS - MARGIN["t"] - MARGIN["b"]
y_lo = cy.min() - RADIUS - 0.22
y_hi = cy.max() + RADIUS + 0.38
span_y = y_hi - y_lo
span_x = span_y * plot_w / plot_h
x_lo, x_hi = -span_x / 2, span_x / 2

# Zone of each item and the zone's visual center, found by sampling the plane
membership = df[circle_names].to_numpy()
gx, gy = np.meshgrid(np.linspace(x_lo, x_hi, 500), np.linspace(y_lo, y_hi, 500))
inside = np.stack([(gx - cx[i]) ** 2 + (gy - cy[i]) ** 2 <= RADIUS**2 for i in range(3)])
OUTSIDE_X, OUTSIDE_Y = x_lo + 0.08 * span_x, y_hi - 0.30
LINE_STEP = 0.20  # vertical spacing of stacked labels, in data units

label_x, label_y = np.zeros(len(df)), np.zeros(len(df))
zone_key = [tuple(row) for row in membership]
for key in dict.fromkeys(zone_key):
    rows = [i for i, k in enumerate(zone_key) if k == key]
    if not any(key):
        label_x[rows], label_y[rows] = OUTSIDE_X, OUTSIDE_Y
        continue
    mask = np.all(inside == np.array(key)[:, None, None], axis=0)
    zx, zy = gx[mask].mean(), gy[mask].mean()
    offsets = (np.arange(len(rows)) - (len(rows) - 1) / 2) * LINE_STEP
    label_x[rows], label_y[rows] = zx, zy - offsets
zone_text = [" + ".join(n for n, m in zip(circle_names, row, strict=True) if m) or "outside" for row in membership]

fig = go.Figure()

theta = np.linspace(0, 2 * np.pi, 240)
fills = ["rgba(0, 158, 115, 0.26)", "rgba(196, 117, 253, 0.26)", "rgba(68, 103, 163, 0.26)"]
for i, name in enumerate(circle_names):
    fig.add_trace(
        go.Scatter(
            x=cx[i] + RADIUS * np.cos(theta),
            y=cy[i] + RADIUS * np.sin(theta),
            fill="toself",
            fillcolor=fills[i],
            line={"color": IMPRINT_PALETTE[i], "width": 3},
            mode="lines",
            name=name,
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Item labels, text only, centered in their zones
fig.add_trace(
    go.Scatter(
        x=label_x,
        y=label_y,
        mode="text",
        text=df[ITEM],
        textposition="middle center",
        textfont={"family": SERIF, "size": 14, "color": INK},
        hovertext=[f"{item}: {zone}" for item, zone in zip(df[ITEM], zone_text, strict=True)],
        hoverinfo="text",
        showlegend=False,
    )
)

# Category names on each circle's outer side
name_x = [cx[0], cx[1] - 0.25, cx[2] + 0.25]
name_y = [cy[0] + RADIUS + 0.06, cy[1] - RADIUS - 0.04, cy[2] - RADIUS - 0.04]
name_anchor = ["bottom", "top", "top"]
for i, name in enumerate(circle_names):
    fig.add_annotation(
        x=name_x[i],
        y=name_y[i],
        text=f"<b>{name.upper()}</b>",
        showarrow=False,
        font={"family": SERIF, "size": 16, "color": IMPRINT_PALETTE[i]},
        xanchor="center",
        yanchor=name_anchor[i],
    )

# Hint above the outside item
fig.add_annotation(
    x=OUTSIDE_X,
    y=OUTSIDE_Y + 0.14,
    text="<i>Neither here nor there</i>",
    showarrow=False,
    font={"family": SERIF, "size": 12, "color": INK_MUTED},
    xanchor="center",
    yanchor="bottom",
)

# Editorial kicker
fig.add_annotation(
    xref="paper",
    yref="paper",
    x=0.5,
    y=1.005,
    text="<i>An entirely subjective taxonomy of things, ranked by vibe.</i>",
    showarrow=False,
    font={"family": SERIF, "size": 12, "color": INK_SOFT},
    xanchor="center",
    yanchor="bottom",
)

fig.update_layout(
    autosize=False,
    width=CANVAS,
    height=CANVAS,
    title={
        "text": "<b>CHARTGEIST</b>  ·  venn-labeled-items · python · plotly · anyplot.ai",
        "font": {"family": SERIF, "size": 20, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.975,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    showlegend=False,
    xaxis={"visible": False, "range": [x_lo, x_hi]},
    yaxis={"visible": False, "range": [y_lo, y_hi]},
    margin=MARGIN,
    font={"family": SERIF, "color": INK},
)

# Square canvas: 600 x 600, scale 4 -> 2400 x 2400 px
fig.write_image(f"plot-{THEME}.png", width=CANVAS, height=CANVAS, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
