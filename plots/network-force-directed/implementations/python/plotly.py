"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_TEAM = "Source team"  # role: source_group
TARGET_TEAM = "Target team"  # role: target_group
NODE = "Node"  # role: extra
TEAM = "Teams"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Social network: 50 nodes in 3 teams, corporate collaboration graph
np.random.seed(42)
team_names = ["Engineering", "Marketing", "Sales"]
team_sizes = [18, 17, 15]
bounds = np.cumsum([0, *team_sizes])
team_by_node = np.repeat(team_names, team_sizes)

# Intra-team edges (dense within-team connections), then sparse cross-team bridges
edge_pairs = []
for lo, hi in zip(bounds[:-1], bounds[1:], strict=True):
    for i in range(lo, hi):
        for j in range(i + 1, hi):
            if np.random.random() < 0.3:
                edge_pairs.append((i, j))
edge_pairs += [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]
df = pd.DataFrame(edge_pairs, columns=[SOURCE, TARGET])
df[SOURCE_TEAM] = team_by_node[df[SOURCE]]
df[TARGET_TEAM] = team_by_node[df[TARGET]]

# Plot
ends = pd.concat(
    [df[[SOURCE, SOURCE_TEAM]].set_axis([NODE, TEAM], axis=1), df[[TARGET, TARGET_TEAM]].set_axis([NODE, TEAM], axis=1)]
)
nodes = ends.drop_duplicates(NODE).sort_values(NODE).reset_index(drop=True)
n = len(nodes)
team_names = list(dict.fromkeys(nodes[TEAM]))
is_bridge = df[SOURCE_TEAM] != df[TARGET_TEAM]
edges_intra = list(zip(df.loc[~is_bridge, SOURCE], df.loc[~is_bridge, TARGET], strict=True))
edges_bridge = list(zip(df.loc[is_bridge, SOURCE], df.loc[is_bridge, TARGET], strict=True))
all_edges = list(zip(df[SOURCE], df[TARGET], strict=True))
row_of = {node: row for row, node in enumerate(nodes[NODE])}
edge_rows = [(row_of[s], row_of[t]) for s, t in all_edges]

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

    for src, tgt in edge_rows:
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
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6)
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

# Bridge edges: dotted lines of the same width — highlight cross-team connections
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
        line={"width": 1.2, "color": INK_MUTED, "dash": "dot"},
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
                "color": IMPRINT_PALETTE[comm_idx % len(IMPRINT_PALETTE)],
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

# Points sampled along every edge, so a label box can avoid covering a link
edge_samples = np.array([pos[s] + t * (pos[e] - pos[s]) for s, e in all_edges for t in np.linspace(0, 1, 40)])

hub_annotations = []
placed_boxes = []
for comm_name in team_names:
    top_node = max(nodes.loc[nodes[TEAM] == comm_name, NODE], key=lambda nid: degrees[nid])
    x, y = pos[top_node]
    # Label box (about 0.24 x 0.06 data units) goes to the nearest spot that covers no node
    half_w, half_h = 0.12, 0.03
    candidates = sorted(
        ((dx, dy) for dx in np.linspace(-0.3, 0.3, 25) for dy in np.linspace(-0.2, 0.2, 21)),
        key=lambda d: np.hypot(d[0] * 0.6, d[1]),
    )
    for dx, dy in candidates:
        cx, cy = x + dx, y + dy
        covers_node = np.any(
            (np.abs(positions[:, 0] - cx) < half_w + 0.03) & (np.abs(positions[:, 1] - cy) < half_h + 0.03)
        )
        covers_edge = np.any(
            (np.abs(edge_samples[:, 0] - cx) < half_w + 0.01) & (np.abs(edge_samples[:, 1] - cy) < half_h + 0.01)
        )
        inside = half_w - 0.04 < cx < 1.04 - half_w and half_h - 0.04 < cy < 1.04 - half_h
        covers_legend = cx + half_w > 0.76 and cy - half_h < 0.24  # legend sits bottom-right
        covers_label = any(
            abs(cx - px) < 2 * half_w + 0.02 and abs(cy - py) < 2 * half_h + 0.02 for px, py in placed_boxes
        )
        if (
            inside
            and not covers_node
            and not covers_edge
            and not covers_legend
            and not covers_label
            and np.hypot((dx) * 0.6, dy) > 0.07
        ):
            break
    placed_boxes.append((cx, cy))
    hub_annotations.append(
        {
            "x": x,
            "y": y,
            "ax": cx,
            "ay": cy,
            "axref": "x",
            "ayref": "y",
            "text": f"{comm_name} hub",
            "showarrow": True,
            "arrowwidth": 1,
            "arrowcolor": INK_SOFT,
            "arrowhead": 0,
            "standoff": 0,
            "font": {"size": 12, "color": INK, "family": "Arial"},
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderwidth": 1,
            "borderpad": 4,
            "xanchor": "center",
            "yanchor": "middle",
        }
    )

hub_annotations.append(
    {
        "xref": "paper",
        "yref": "paper",
        "x": 0.5,
        "y": -0.01,
        "text": "Node size = number of connections (degree); dotted lines link teams",
        "showarrow": False,
        "font": {"size": 12, "color": INK_SOFT, "family": "Arial"},
        "xanchor": "center",
        "yanchor": "top",
    }
)

fig.update_layout(
    autosize=False,
    title={"text": title_str, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [-0.04, 1.04]},
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [-0.04, 1.04]},
    legend={
        "title": {"text": TEAM, "font": {"size": 12, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.98,
        "y": 0.02,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    annotations=hub_annotations,
    margin={"l": 30, "r": 30, "t": 70, "b": 55},
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
