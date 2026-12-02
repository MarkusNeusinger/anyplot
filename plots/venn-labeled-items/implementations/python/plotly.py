"""anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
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

# Imprint palette: all eight positions, one per circle in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FILL_ALPHA = 0.26
SERIF = "Georgia, 'Times New Roman', serif"

# Constants: the standard three-circle Venn layout, true for any items
RADIUS = 1.0
CENTER_DIST = 0.55
# Per-zone anchor (x, y, textposition) with outward-pointing alignment:
# left sector points left, right sector points right, bottom-center floats below its marker.
ZONE_ANCHORS = {
    "A": (0.0, 1.07, "middle right"),
    "B": (-0.95, -0.30, "middle left"),
    "C": (0.95, -0.30, "middle right"),
    "AB": (-0.50, 0.30, "middle left"),
    "AC": (0.50, 0.30, "middle right"),
    "BC": (0.0, -0.55, "bottom center"),
    "ABC": (0.0, 0.0, "middle right"),
    "outside": (-2.20, 1.55, "middle right"),
}
# Spread offsets when several items share a zone (data units, vertical)
ZONE_OFFSETS = {
    1: [(0.0, 0.0)],
    2: [(0.0, 0.18), (0.0, -0.18)],
    3: [(0.0, 0.28), (0.0, 0.0), (0.0, -0.28)],
    4: [(0.0, 0.42), (0.0, 0.14), (0.0, -0.14), (0.0, -0.42)],
}
X_RANGE = (-3.0, 2.2)
Y_RANGE = (-1.7, 3.06)

# Columns: set these to your table's column names
CIRCLES = "Circle"  # role: circles
NAME = "Category"  # role: name
ITEMS = "Items"  # role: items
LABEL = "Item"  # role: label
ZONE = "Zone"  # role: zone

# Data: replace this block with your own tables, for example items = pd.read_csv("items.csv")
# Editorial Chartgeist-style commentary on tech/culture; zones are A, B, C, AB, AC, BC, ABC, outside
# The first three rows name the circles; the rest are items and carry no category name
df = pd.DataFrame(
    {
        NAME: ["Overhyped", "Actually Useful", "Secretly Loved"] + [None] * 12,
        LABEL: [
            "NFTs",
            "Crypto Bros",
            "Metaverse",
            "Google Maps",
            "VS Code",
            "Dishwasher",
            "ABBA",
            "Slippers",
            "Crocs",
            "ChatGPT",
            "Slack",
            "Vinyl Records",
            "Dolly Parton",
            "Sourdough",
            "Beige Walls",
        ],
        ZONE: ["A"] * 3 + ["B"] * 3 + ["C"] * 3 + ["AB"] * 2 + ["AC", "BC", "ABC", "outside"],
    }
)


# Plot
def to_rgba(hex_color, alpha):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r}, {g}, {b}, {alpha})"


circles = df[NAME].dropna().tolist()
angles = [np.pi / 2 + 2 * np.pi * i / 3 for i in range(3)]
cx = [CENTER_DIST * np.cos(a) for a in angles]
cy = [CENTER_DIST * np.sin(a) for a in angles]

placed = []
for zone, rows in df.groupby(ZONE, sort=False):
    ax, ay, tpos = ZONE_ANCHORS.get(zone, ZONE_ANCHORS[max(ZONE_ANCHORS, key=len)])
    n = len(rows)
    offsets = ZONE_OFFSETS.get(n, [(i * 0.28 - 0.14 * (n - 1), 0.0) for i in range(n)])
    for label, (dx, dy) in zip(rows[LABEL], offsets, strict=False):
        placed.append((ax + dx, ay + dy, label, zone, tpos))

# Build figure
fig = go.Figure()

# Filled circles
theta = np.linspace(0, 2 * np.pi, 240)
for i in range(min(3, len(circles))):
    fig.add_trace(
        go.Scatter(
            x=cx[i] + RADIUS * np.cos(theta),
            y=cy[i] + RADIUS * np.sin(theta),
            fill="toself",
            fillcolor=to_rgba(IMPRINT_PALETTE[i], FILL_ALPHA),
            line={"color": IMPRINT_PALETTE[i], "width": 3},
            mode="lines",
            name=circles[i],
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Item markers + labels — one trace per text position to mix alignments
for tpos in sorted({p[4] for p in placed}):
    pts = [p for p in placed if p[4] == tpos]
    fig.add_trace(
        go.Scatter(
            x=[p[0] for p in pts],
            y=[p[1] for p in pts],
            mode="markers+text",
            marker={"size": 11, "color": INK, "line": {"width": 0}},
            text=[f" {p[2]} " for p in pts],
            textposition=tpos,
            textfont={"family": SERIF, "size": 13, "color": INK},
            hovertext=[f"{p[2]} — {p[3]}" for p in pts],
            hoverinfo="text",
            showlegend=False,
        )
    )

# Category labels outside each circle
category_label_positions = [
    (cx[0], cy[0] + RADIUS + 0.32, "center", "bottom"),
    (cx[1] - RADIUS * 0.55, cy[1] - RADIUS - 0.05, "right", "top"),
    (cx[2] + RADIUS * 0.55, cy[2] - RADIUS - 0.05, "left", "top"),
]

for i, ((lx, ly, xa, ya), name) in enumerate(zip(category_label_positions, circles, strict=False)):
    fig.add_annotation(
        x=lx,
        y=ly,
        text=f"<b>{name.upper()}</b>",
        showarrow=False,
        font={"family": SERIF, "size": 15, "color": IMPRINT_PALETTE[i]},
        xanchor=xa,
        yanchor=ya,
    )

# Hint label for the "outside" cluster
fig.add_annotation(
    x=ZONE_ANCHORS["outside"][0],
    y=ZONE_ANCHORS["outside"][1] + 0.32,
    text="<i>Neither here nor there</i>",
    showarrow=False,
    font={"family": SERIF, "size": 11, "color": INK_MUTED},
    xanchor="left",
    yanchor="bottom",
)

# Editorial subtitle / kicker
fig.add_annotation(
    xref="paper",
    yref="paper",
    x=0.5,
    y=1.005,
    text="<i>An entirely subjective taxonomy of things, ranked by vibe.</i>",
    showarrow=False,
    font={"family": SERIF, "size": 11, "color": INK_SOFT},
    xanchor="center",
    yanchor="bottom",
)

# Use explicit x/y ranges with equal pixel density (no scaleanchor) so circles render round.
# Base canvas: 600×600, margins l=80 r=40 t=100 b=60 → plot area 480×440 px.
# x range 5.2 units → 480/5.2 ≈ 92.3 px/unit; y range 4.76 units → 440/4.76 ≈ 92.4 px/unit.
# y range shifted up 0.41 units to centre diagram and eliminate bottom dead space.
fig.update_layout(
    meta={"circles": CIRCLES, "items": ITEMS},
    autosize=False,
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
    xaxis={"visible": False, "range": X_RANGE},
    yaxis={"visible": False, "range": Y_RANGE},
    margin={"l": 80, "r": 40, "t": 100, "b": 60},
    font={"family": SERIF, "color": INK},
)

# Square canvas — canonical plotly square: width=600, height=600, scale=4 → 2400×2400 px
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
