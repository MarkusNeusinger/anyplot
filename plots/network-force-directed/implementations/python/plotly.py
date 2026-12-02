"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source"  # role: edges
TARGET = "Target"  # role: extra
NODE = "Node"  # role: nodes
TEAM = "Teams"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Social network: 50 nodes in 3 teams, corporate collaboration graph
np.random.seed(42)
team_names = ["Engineering", "Marketing", "Sales"]
team_sizes = [18, 17, 15]
bounds = np.cumsum([0, *team_sizes])
nodes = pd.DataFrame({NODE: np.arange(bounds[-1]), TEAM: np.repeat(team_names, team_sizes)})

# Intra-team edges (dense within-team connections), then sparse cross-team bridges
edge_pairs = []
for lo, hi in zip(bounds[:-1], bounds[1:], strict=True):
    for i in range(lo, hi):
        for j in range(i + 1, hi):
            if np.random.random() < 0.3:
                edge_pairs.append((i, j))
edge_pairs += [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]
df = pd.DataFrame(edge_pairs, columns=[SOURCE, TARGET])

# Plot
n = len(nodes)
team_names = list(dict.fromkeys(nodes[TEAM]))
team_of = dict(zip(nodes[NODE], nodes[TEAM], strict=True))
is_bridge = df[SOURCE].map(team_of) != df[TARGET].map(team_of)
edges_intra = list(zip(df.loc[~is_bridge, SOURCE], df.loc[~is_bridge, TARGET], strict=True))
edges_bridge = list(zip(df.loc[is_bridge, SOURCE], df.loc[is_bridge, TARGET], strict=True))
all_edges = list(zip(df[SOURCE], df[TARGET], strict=True))

# Force-directed layout: Fruchterman-Reingold algorithm
positions = np.random.rand(n, 2) * 2 - 1
k = 0.5

for iteration in range(200):
    displacement = np.zeros((n, 2))

    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            repulsive_force = (k * k / dist) * (diff / dist)
            displacement[i] += repulsive_force
            displacement[j] -= repulsive_force

    for src, tgt in all_edges:
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        attractive_force = (dist * dist / k) * (diff / dist)
        displacement[src] -= attractive_force
        displacement[tgt] += attractive_force

    temperature = 1 - iteration / 200
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.15 * temperature)

pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.86 + 0.07
pos = dict(zip(nodes[NODE], positions, strict=True))

# Node degrees
degrees = dict.fromkeys(nodes[NODE], 0)
for src, tgt in all_edges:
    degrees[src] += 1
    degrees[tgt] += 1

fig = go.Figure()

# Intra-community edges: thin and subtle — team cohesion background
intra_x, intra_y = [], []
for src, tgt in edges_intra:
    x0, y0 = pos[src]
    x1, y1 = pos[tgt]
    intra_x.extend([x0, x1, None])
    intra_y.extend([y0, y1, None])

fig.add_trace(
    go.Scatter(
        x=intra_x,
        y=intra_y,
        mode="lines",
        line={"width": 1.2, "color": INK_SOFT},
        opacity=0.2,
        hoverinfo="none",
        showlegend=False,
    )
)

# Bridge edges: thicker dotted lines — highlight cross-team connections
bridge_x, bridge_y = [], []
for src, tgt in edges_bridge:
    x0, y0 = pos[src]
    x1, y1 = pos[tgt]
    bridge_x.extend([x0, x1, None])
    bridge_y.extend([y0, y1, None])

fig.add_trace(
    go.Scatter(
        x=bridge_x,
        y=bridge_y,
        mode="lines",
        line={"width": 2.2, "color": INK_MUTED, "dash": "dot"},
        opacity=0.65,
        hoverinfo="none",
        name="Cross-team link",
        showlegend=True,
    )
)

# Node traces: one per community for legend grouping
for comm_idx, comm_name in enumerate(team_names):
    comm_ids = list(nodes.loc[nodes[TEAM] == comm_name, NODE])
    x_vals = [pos[nid][0] for nid in comm_ids]
    y_vals = [pos[nid][1] for nid in comm_ids]
    sizes = [10 + degrees[nid] * 2 for nid in comm_ids]
    hover_text = [f"Node {nid}<br>Team: {comm_name}<br>Connections: {degrees[nid]}" for nid in comm_ids]

    fig.add_trace(
        go.Scatter(
            x=x_vals,
            y=y_vals,
            mode="markers",
            marker={
                "size": sizes,
                "color": IMPRINT_PALETTE[comm_idx],
                "line": {"width": 2, "color": PAGE_BG},
                "opacity": 0.92,
            },
            name=comm_name,
            text=hover_text,
            hoverinfo="text",
        )
    )

# Hub annotations: label the top-degree node per community only
title_str = "network-force-directed · python · plotly · anyplot.ai"
n_chars = len(title_str)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(round(16 * ratio), 11)

hub_annotations = []
for comm_name in team_names:
    top_node = max(nodes.loc[nodes[TEAM] == comm_name, NODE], key=lambda nid: degrees[nid])
    x, y = pos[top_node]
    hub_annotations.append(
        {
            "x": x,
            "y": y + 0.055,
            "text": f"{comm_name} hub",
            "showarrow": False,
            "font": {"size": 12, "color": INK, "family": "Arial"},
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderwidth": 1,
            "borderpad": 4,
            "xanchor": "center",
            "yanchor": "bottom",
        }
    )

fig.update_layout(
    autosize=False,
    title={"text": title_str, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [-0.05, 1.05]},
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [-0.05, 1.05]},
    legend={
        "title": {"text": TEAM, "font": {"size": 12, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.02,
        "y": 0.98,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    annotations=hub_annotations,
    margin={"l": 40, "r": 40, "t": 80, "b": 40},
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
