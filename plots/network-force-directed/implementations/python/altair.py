""" anyplot.ai
network-force-directed: Force-Directed Graph
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import os
import sys


# Prevent this file from shadowing the installed altair package (same filename as the library).
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not (p and os.path.abspath(p) == _here)]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
EDGE_COLOR = "#6B6A63" if THEME == "light" else "#A8A79F"
BRIDGE_STROKE = "#DDCC77"  # amber accent for cross-community bridge nodes

# Imprint palette: all eight positions, one per community in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_TEAM = "Source team"  # role: source_group
TARGET_TEAM = "Target team"  # role: target_group
NODE = "Node"  # role: extra
TEAM = "Team"  # role: extra
CONNECTIONS = "Connections"  # role: extra
ROLE = "Role"  # role: extra
SOURCE_NAME = "Source name"  # role: extra
TARGET_NAME = "Target name"  # role: extra
NAME = "Name"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
np.random.seed(42)
community_sizes = [18, 17, 15]
community_names = ["Engineering", "Marketing", "Sales"]
bounds = np.cumsum([0, *community_sizes])

# Dense intra-community edges + sparse inter-community bridges
edge_list = []
for start, end in zip(bounds[:-1], bounds[1:], strict=True):
    for i in range(start, end):
        for j in range(i + 1, end):
            if np.random.random() < 0.3:
                edge_list.append((i, j))
edge_list += [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]
team_of_id = dict(zip(range(bounds[-1]), np.repeat(community_names, community_sizes), strict=True))
first_names = (
    "Ava Ben Cleo Dev Elin Finn Gia Hugo Iris Jon Kai Lena Milo Nia Omar Pia Quinn Rosa Sam Tess "
    + "Uma Vik Wren Xan Yara Zed Abel Bria Cruz Dina Eli Faye Gus Hana Igor Jade Karl Lia Matt Nora "
    + "Otto Paz Rhea Seth Tara Uri Vera Walt Xena Yusuf"
).split()
person = dict(enumerate(first_names))
df = pd.DataFrame(edge_list, columns=[SOURCE, TARGET])
df[SOURCE_TEAM] = df[SOURCE].map(team_of_id)
df[TARGET_TEAM] = df[TARGET].map(team_of_id)
df[SOURCE_NAME] = df[SOURCE].map(person)
df[TARGET_NAME] = df[TARGET].map(person)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
teams = (
    pd.concat(
        [
            df[[SOURCE, SOURCE_TEAM, SOURCE_NAME]].set_axis([NODE, TEAM, NAME], axis=1),
            df[[TARGET, TARGET_TEAM, TARGET_NAME]].set_axis([NODE, TEAM, NAME], axis=1),
        ]
    )
    .drop_duplicates(NODE)
    .sort_values(NODE)
)
node_ids = teams[NODE].to_numpy()
n = len(node_ids)
index_of = {node: idx for idx, node in enumerate(node_ids)}
src = df[SOURCE].map(index_of).to_numpy()
tgt = df[TARGET].map(index_of).to_numpy()

# Fruchterman-Reingold force-directed layout
positions = np.random.rand(n, 2) * 2 - 1
k = 0.5
iterations = 200
for iteration in range(iterations):
    displacement = np.zeros((n, 2))
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            repulsive = (k * k / dist) * (diff / dist)
            displacement[i] += repulsive
            displacement[j] -= repulsive
    for s_i, t_i in zip(src, tgt, strict=True):
        diff = positions[s_i] - positions[t_i]
        dist = max(np.linalg.norm(diff), 0.01)
        attractive = (dist * dist / k) * (diff / dist)
        displacement[s_i] -= attractive
        displacement[t_i] += attractive
    temperature = 1 - iteration / iterations
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.15 * temperature)

# Normalize to 95% of the view to maximize space utilization
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.95 + 0.025

# Node table: degree and bridge flag derived from the edge list
degree = np.bincount(np.concatenate([src, tgt]), minlength=n)
team_of = teams[TEAM].to_numpy()
cross = team_of[src] != team_of[tgt]
is_bridge = np.zeros(n, dtype=bool)
is_bridge[src[cross]] = True
is_bridge[tgt[cross]] = True
node_df = pd.DataFrame(
    {
        NODE: node_ids,
        NAME: teams[NAME].to_numpy(),
        "x": positions[:, 0],
        "y": positions[:, 1],
        TEAM: team_of,
        CONNECTIONS: degree,
        ROLE: np.where(is_bridge, "Cross-team bridge", "Team member"),
    }
)

# Edge segments (long-form, two rows per edge)
edge_df = pd.DataFrame(
    {
        "edge_id": np.repeat(np.arange(len(df)), 2),
        "x": np.column_stack([positions[src, 0], positions[tgt, 0]]).ravel(),
        "y": np.column_stack([positions[src, 1], positions[tgt, 1]]).ravel(),
        "order": np.tile([0, 1], len(df)),
    }
)

# Label only the four most-connected nodes to avoid clutter
hub_df = node_df.nlargest(4, CONNECTIONS).copy()
hub_df["label"] = hub_df[NAME]

# Edges layer: thin and light so the structure shows
edges_chart = (
    alt.Chart(edge_df)
    .mark_line(strokeWidth=1.3, opacity=0.45)
    .encode(
        x=alt.X("x:Q", axis=None),
        y=alt.Y("y:Q", axis=None),
        detail="edge_id:N",
        order="order:O",
        color=alt.value(EDGE_COLOR),
    )
)

# Nodes layer: bridge nodes get an amber outline, explained by the Role legend
nodes_chart = (
    alt.Chart(node_df)
    .mark_circle(strokeWidth=1.8, opacity=0.95)
    .encode(
        x=alt.X("x:Q", axis=None),
        y=alt.Y("y:Q", axis=None),
        size=alt.Size(
            CONNECTIONS.translate(ESCAPE),
            type="quantitative",
            title=CONNECTIONS,
            scale=alt.Scale(range=[60, 400]),
            legend=alt.Legend(
                titleFontSize=11,
                labelFontSize=11,
                values=np.unique(np.linspace(degree.min(), degree.max(), 5).round()).tolist(),
            ),
        ),
        color=alt.Color(
            TEAM.translate(ESCAPE),
            type="nominal",
            title=TEAM,
            sort=None,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=alt.Legend(titleFontSize=11, labelFontSize=11, symbolSize=100),
        ),
        stroke=alt.Stroke(
            ROLE.translate(ESCAPE),
            type="nominal",
            title=ROLE,
            sort=None,
            scale=alt.Scale(domain=["Cross-team bridge", "Team member"], range=[BRIDGE_STROKE, PAGE_BG]),
            legend=alt.Legend(titleFontSize=11, labelFontSize=11, symbolSize=100, symbolStrokeWidth=3),
        ),
        tooltip=[
            alt.Tooltip(TEAM.translate(ESCAPE), type="nominal", title=TEAM),
            alt.Tooltip(CONNECTIONS.translate(ESCAPE), type="quantitative", title=CONNECTIONS),
            alt.Tooltip(ROLE.translate(ESCAPE), type="nominal", title=ROLE),
        ],
    )
)

# Hub labels: placed just outside the node, on the side facing away from its team's centroid (data units)
team_centre = node_df.groupby(TEAM)[["x", "y"]].transform("mean")
away = hub_df[["x", "y"]] - team_centre.loc[hub_df.index]
away = away.div(np.hypot(away["x"], away["y"]), axis=0)
hub_pos = hub_df.assign(x=hub_df["x"] + 0.045 * away["x"], y=hub_df["y"] + 0.06 * away["y"])
hub_labels = (
    alt.Chart(hub_pos)
    .mark_text(fontSize=13, fontWeight="bold", color=INK)
    .encode(x=alt.X("x:Q", axis=None), y=alt.Y("y:Q", axis=None), text="label:N")
)

chart = (
    alt.layer(edges_chart, nodes_chart, hub_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "network-force-directed · python · altair · anyplot.ai", fontSize=16, color=INK, anchor="start", offset=10
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        symbolFillColor=INK_SOFT,
        padding=8,
        cornerRadius=4,
    )
)

# Save PNG (3200 x 1800) and the interactive HTML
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
