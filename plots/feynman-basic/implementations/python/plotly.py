""" anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: plotly 7.1.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — one color per particle type, canonical order
COLORS = {
    "fermion": "#009E73",  # Imprint green — top quarks (solid, arrow)
    "gluon": "#C475FD",  # Imprint lavender — gluons (curly)
    "photon": "#4467A3",  # Imprint blue — photons (wavy)
    "boson": "#BD8233",  # Imprint ochre — Higgs scalar (dashed)
}
LINE_W = 4

# Data: gluon fusion gg -> H -> gamma gamma through two top-quark triangles.
# All four line types in one diagram: gluon (curly), fermion (solid + arrow),
# scalar H (dashed), photon (wavy). Schematic layout, time runs left to right.
vertices = {
    "g1": (0.55, 0.72),  # upper gluon meets the top loop
    "g2": (0.55, 0.28),  # lower gluon meets the top loop
    "h1": (0.95, 0.50),  # top loop emits the Higgs
    "h2": (1.55, 0.50),  # Higgs enters the second top loop
    "p1": (1.95, 0.72),  # upper photon leaves
    "p2": (1.95, 0.28),  # lower photon leaves
}

# Fermion arrows run around each loop in one direction (clockwise)
propagators = [
    {"from": (0.0, 0.90), "to": "g1", "type": "gluon", "label": "g", "offset": (0.03, 0.095)},
    {"from": (0.0, 0.10), "to": "g2", "type": "gluon", "label": "g", "offset": (0.03, -0.095)},
    {"from": "g1", "to": "h1", "type": "fermion", "label": "t", "offset": (0.04, 0.075)},
    {"from": "h1", "to": "g2", "type": "fermion", "label": "t", "offset": (0.04, -0.075)},
    {"from": "g2", "to": "g1", "type": "fermion", "label": "t", "offset": (-0.06, 0.0)},
    {"from": "h1", "to": "h2", "type": "boson", "label": "H", "offset": (0.0, 0.07)},
    {"from": "h2", "to": "p1", "type": "fermion", "label": "t", "offset": (-0.04, 0.075)},
    {"from": "p1", "to": "p2", "type": "fermion", "label": "t", "offset": (0.06, 0.0)},
    {"from": "p2", "to": "h2", "type": "fermion", "label": "t", "offset": (-0.04, -0.075)},
    {"from": "p1", "to": (2.5, 0.90), "type": "photon", "label": "γ", "offset": (-0.03, 0.095)},
    {"from": "p2", "to": (2.5, 0.10), "type": "photon", "label": "γ", "offset": (-0.03, -0.095)},
]

# Plot
fig = go.Figure()
for prop in propagators:
    p0 = vertices[prop["from"]] if isinstance(prop["from"], str) else prop["from"]
    p1 = vertices[prop["to"]] if isinstance(prop["to"], str) else prop["to"]
    color = COLORS[prop["type"]]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = np.sqrt(dx**2 + dy**2)
    ptype = prop["type"]

    if ptype == "fermion":
        fig.add_trace(
            go.Scatter(
                x=[p0[0], p1[0]],
                y=[p0[1], p1[1]],
                mode="lines",
                line={"color": color, "width": LINE_W},
                showlegend=False,
                hovertemplate=f"<b>{prop['label']}</b><extra></extra>",
            )
        )
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        ndx, ndy = dx / length, dy / length
        fig.add_annotation(
            x=mx + 0.018 * ndx,
            y=my + 0.018 * ndy,
            ax=mx - 0.05 * ndx,
            ay=my - 0.05 * ndy,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=3,
            arrowsize=1.5,
            arrowwidth=3.5,
            arrowcolor=color,
            text="",
        )

    elif ptype in ("photon", "gluon"):
        t = np.linspace(0, 1, 600)
        ux, uy = dx / length, dy / length
        perp_x, perp_y = -uy, ux
        taper = np.minimum(t / 0.08, 1.0) * np.minimum((1 - t) / 0.08, 1.0)
        if ptype == "photon":
            phase = 2 * np.pi * 6 * t
            along = t * length
            across = 0.025 * np.sin(phase) * taper
        else:  # gluon: coil whose loops step back along the line
            phase = 2 * np.pi * 6 * t
            along = t * length - 0.035 * np.sin(phase) * taper
            across = 0.035 * np.cos(phase) * taper
        fig.add_trace(
            go.Scatter(
                x=p0[0] + along * ux + across * perp_x,
                y=p0[1] + along * uy + across * perp_y,
                mode="lines",
                line={"color": color, "width": LINE_W},
                showlegend=False,
                hovertemplate=f"<b>{prop['label']}</b><extra></extra>",
            )
        )

    elif ptype == "boson":
        fig.add_trace(
            go.Scatter(
                x=[p0[0], p1[0]],
                y=[p0[1], p1[1]],
                mode="lines",
                line={"color": color, "width": LINE_W, "dash": "10px,6px"},
                showlegend=False,
                hovertemplate=f"<b>{prop['label']}</b><extra></extra>",
            )
        )

    # Particle label at propagator midpoint + offset
    lx = (p0[0] + p1[0]) / 2 + prop["offset"][0]
    ly = (p0[1] + p1[1]) / 2 + prop["offset"][1]
    fig.add_annotation(
        x=lx,
        y=ly,
        text=f"<b>{prop['label']}</b>",
        showarrow=False,
        font={"size": 22, "color": color, "family": "serif"},
        xanchor="center",
        yanchor="middle",
    )

# Vertex dots (theme-adaptive ink color)
for name, (vx, vy) in vertices.items():
    fig.add_trace(
        go.Scatter(
            x=[vx],
            y=[vy],
            mode="markers",
            marker={"size": 16, "color": INK, "line": {"width": 2.5, "color": PAGE_BG}},
            showlegend=False,
            hovertemplate=f"<b>Vertex {name}</b><br>Interaction point<extra></extra>",
        )
    )

# Legend — 4 particle types with miniature line samples, horizontal row at bottom
leg_items = [
    ("fermion", "Fermion (solid)"),
    ("gluon", "Gluon (curly)"),
    ("boson", "Higgs (dashed)"),
    ("photon", "Photon (wavy)"),
]
legend_ts = np.linspace(0, 1, 300)
legend_taper = np.minimum(legend_ts / 0.1, 1.0) * np.minimum((1 - legend_ts) / 0.1, 1.0)
lw_len = 0.16
x_starts = [0.05, 0.68, 1.30, 1.90]
y_leg = -0.07

for j, (ptype, desc) in enumerate(leg_items):
    lx = x_starts[j]
    ly = y_leg
    col = COLORS[ptype]

    if ptype == "fermion":
        fig.add_shape(type="line", x0=lx, y0=ly, x1=lx + lw_len, y1=ly, line={"color": col, "width": 3})
        fig.add_annotation(
            x=lx + lw_len * 0.62,
            y=ly,
            ax=lx + lw_len * 0.38,
            ay=ly,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=3,
            arrowsize=1.8,
            arrowwidth=2.5,
            arrowcolor=col,
            text="",
        )
    elif ptype == "boson":
        fig.add_shape(
            type="line", x0=lx, y0=ly, x1=lx + lw_len, y1=ly, line={"color": col, "width": 3, "dash": "10px,6px"}
        )
    else:
        theta_s = 2 * np.pi * 3 * legend_ts
        if ptype == "photon":
            px = lx + legend_ts * lw_len
            py = ly + 0.016 * np.sin(theta_s) * legend_taper
        else:
            px = lx + legend_ts * lw_len - 0.016 * np.sin(theta_s) * legend_taper
            py = ly + 0.016 * np.cos(theta_s) * legend_taper
        fig.add_trace(
            go.Scatter(x=px, y=py, mode="lines", line={"color": col, "width": 2.5}, showlegend=False, hoverinfo="skip")
        )

    fig.add_annotation(
        x=lx + lw_len + 0.02,
        y=ly,
        text=desc,
        showarrow=False,
        font={"size": 14, "color": col},
        xanchor="left",
        yanchor="middle",
    )

# Time axis arrow (bottom of diagram)
fig.add_annotation(
    x=1.0,
    y=-0.15,
    ax=0.05,
    ay=-0.15,
    xref="x",
    yref="y",
    axref="x",
    ayref="y",
    showarrow=True,
    arrowhead=2,
    arrowsize=2,
    arrowwidth=2,
    arrowcolor=INK_MUTED,
    text="",
)
fig.add_annotation(
    x=0.52, y=-0.195, text="<i>time</i>", showarrow=False, font={"size": 18, "color": INK_MUTED}, xanchor="center"
)

# Title: under 67 chars, default 16px applies
title = "Gluon fusion · feynman-basic · python · plotly · anyplot.ai"

fig.update_layout(
    autosize=False,
    margin={"l": 40, "r": 40, "t": 70, "b": 40},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "serif"},
    title={"text": title, "font": {"size": 16, "family": "serif"}, "x": 0.5, "xanchor": "center"},
    xaxis={"visible": False, "range": [-0.07, 2.577], "fixedrange": True},  # equal x/y scale so loops stay round
    yaxis={"visible": False, "range": [-0.25, 1.0], "fixedrange": True},
    showlegend=False,
)

# Save — canvas: 3200 × 1800 (landscape)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
