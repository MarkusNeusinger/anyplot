"""anyplot.ai
arc-basic: Basic Arc Diagram
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-30
"""

import sys


sys.path = sys.path[1:]  # Prevent self-import: script dir is removed so 'import plotly' finds the package

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
HEIGHT_PER_STEP = 0.5  # arc height per node position of distance between its ends
MIN_WIDTH, MAX_WIDTH = 3.0, 7.0  # line width of the weakest and the strongest tier
MIN_ALPHA, MAX_ALPHA = 0.8, 0.95  # opacity of the weakest and the strongest tier


def with_alpha(hex_color, alpha):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"


# Columns: set these to your table's column names
SOURCE = "Source"  # role: nodes
TARGET = "Target"  # role: edges
WEIGHT = "Weight"  # role: weights

# Data: replace this block with your own edge list, for example df = pd.read_csv("interactions.csv")
# Nodes sit on the line in the order of their first appearance in the edge list.
df = pd.DataFrame(
    {
        SOURCE: ["Alice", "Bob", "Alice", "Carol", "David", "Eve", "Frank", "Alice", "Carol", "Bob", "David", "Grace"],
        TARGET: ["Bob", "Carol", "David", "Eve", "Frank", "Grace", "Henry", "Iris", "Jack", "Eve", "Henry", "Jack"],
        WEIGHT: [3, 2, 2, 3, 2, 2, 3, 1, 2, 2, 1, 2],
    }
)

# Plot: reads only df and the constants above
nodes = list(pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel()))
n_nodes = len(nodes)
position = {name: i for i, name in enumerate(nodes)}
tiers = sorted(df[WEIGHT].unique())
tier_share = {w: (i / (len(tiers) - 1) if len(tiers) > 1 else 1.0) for i, w in enumerate(tiers)}
tier_style = {
    w: {
        "color": with_alpha(IMPRINT_PALETTE[i], MIN_ALPHA + (MAX_ALPHA - MIN_ALPHA) * tier_share[w]),
        "width": MIN_WIDTH + (MAX_WIDTH - MIN_WIDTH) * tier_share[w],
    }
    for i, w in enumerate(tiers)
}

fig = go.Figure()
trace_weights = []

# Parabolic arcs: height grows with the distance between the two nodes
t = np.linspace(0, 1, 50)
for src, tgt, weight in df[[SOURCE, TARGET, WEIGHT]].itertuples(index=False):
    x_src, x_tgt = position[src], position[tgt]
    distance = abs(x_tgt - x_src)
    fig.add_trace(
        go.Scatter(
            x=x_src + t * (x_tgt - x_src),
            y=HEIGHT_PER_STEP * distance * 4 * t * (1 - t),
            mode="lines",
            line=tier_style[weight],
            hovertemplate=(
                f"<b>{src} — {tgt}</b><br>{WEIGHT}: <b>{weight}</b><br>Distance: {distance} positions<extra></extra>"
            ),
            showlegend=False,
        )
    )
    trace_weights.append(weight)

# Dummy traces for legend entries, strongest first
for w in reversed(tiers):
    fig.add_trace(
        go.Scatter(x=[None], y=[None], mode="lines", line=tier_style[w], name=f"{WEIGHT} {w}", showlegend=True)
    )
    trace_weights.append(w)

# Node markers on the baseline, with the per-node connection count on hover
conn_count = pd.concat([df[SOURCE], df[TARGET]]).value_counts().reindex(nodes).to_numpy()
fig.add_trace(
    go.Scatter(
        x=np.arange(n_nodes),
        y=np.zeros(n_nodes),
        mode="markers+text",
        marker={"size": 20, "color": ELEVATED_BG, "line": {"width": 2.5, "color": INK}},
        text=nodes,
        textposition="bottom center",
        textfont={"size": 14, "color": INK},
        customdata=conn_count,
        hovertemplate="<b>%{text}</b><br>Connections: %{customdata}<extra></extra>",
        showlegend=False,
    )
)
trace_weights.append(None)

# Horizontal baseline
fig.add_shape(type="line", x0=-0.3, x1=n_nodes - 0.7, y0=0, y1=0, line={"width": 1.5, "color": INK_SOFT})

# Interactive filter buttons (Plotly updatemenus): all tiers, or one at a time
filter_options = [("All", set(tiers))] + [(f"{WEIGHT} {w}", {w}) for w in reversed(tiers)]
buttons = [
    {"label": label, "method": "update", "args": [{"visible": [tw is None or tw in keep for tw in trace_weights]}]}
    for label, keep in filter_options
]

# Title with subtitle
title_text = "Character Interactions · arc-basic · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * 67 / len(title_text))) if len(title_text) > 67 else 16
title_html = (
    f"<b>{title_text}</b>"
    f"<br><span style='font-size:13px;color:{INK_MUTED};font-weight:normal'>"
    f"{n_nodes} characters · {len(df)} connections</span>"
)
max_distance = (df[TARGET].map(position) - df[SOURCE].map(position)).abs().max()
max_height = HEIGHT_PER_STEP * max_distance

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    template="plotly_white",
    font={"color": INK},
    title={
        "text": title_html,
        "font": {"size": title_fontsize, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    xaxis={
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "showline": False,
        "range": [-0.6, n_nodes - 0.4],
    },
    yaxis={
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "showline": False,
        "range": [-0.3 * max_height, max_height * 1.5],
    },
    hovermode="closest",
    hoverlabel={"bgcolor": ELEVATED_BG, "font_size": 16, "font_color": INK, "bordercolor": INK_SOFT},
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    legend={
        "title": {"text": f"{WEIGHT} (connection strength)", "font": {"size": 14, "color": INK}},
        "font": {"size": 12, "color": INK_SOFT},
        "x": 0.98,
        "y": 0.98,
        "xanchor": "right",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    updatemenus=[
        {
            "type": "buttons",
            "direction": "right",
            "x": 0.02,
            "y": 0.98,
            "xanchor": "left",
            "yanchor": "top",
            "buttons": buttons,
            "showactive": THEME == "light",
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "font": {"size": 12, "color": INK},
            "pad": {"r": 8, "t": 8},
        }
    ],
)

# Save — canvas target: 3200 × 1800 px (landscape, width=800 height=450 scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(
    f"plot-{THEME}.html",
    include_plotlyjs="cdn",
    config={
        "displaylogo": False,
        "modeBarButtonsToRemove": ["lasso2d", "select2d"],
        "toImageButtonOptions": {"width": 3200, "height": 1800, "scale": 1},
    },
)
