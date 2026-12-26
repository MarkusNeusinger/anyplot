"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Character A"  # role: source
TARGET = "Character B"  # role: target
SOURCE_GROUP = "Group of A"  # role: source_group
TARGET_GROUP = "Group of B"  # role: target_group
NODE = "Character"  # role: extra
GROUP = "Group"  # role: extra
LINKS = "Links"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("scenes.csv")
# Characters of an invented novel who appear in the same scene: 32 names in four groups, 66 pairs
groups = {
    "House Ardane": ["Aldric Ardane", "Maren Ardane", "Corwin Hale", "Isolde Ardane"]
    + ["Tobias Wren", "Edda Marsh", "Perrin Cole", "Lyra Fenn"],
    "House Veyl": ["Cassia Veyl", "Roderic Veyl", "Odette Voss", "Hadrian Pell"]
    + ["Sabine Thorne", "Quill Veyl", "Mirela Dunn", "Garrick Lowe"],
    "The Gilded Stag": ["Bram Stagg", "Nell Pickett", "Osric Tam", "Wilhelmina Joss"]
    + ["Fitch Barlow", "Dorothea Ash", "Jory Penn", "Hob Marlow"],
    "Abbey of St. Orrin": ["Brother Anselm", "Sister Berenice", "Brother Cadoc", "Sister Delphine"]
    + ["Brother Emeric", "Prior Fulbert", "Sister Gwenllian", "Brother Hilarion"],
}
group_of = {name: group for group, members in groups.items() for name in members}
scenes = [
    ("Aldric Ardane", "Brother Hilarion"),
    ("Aldric Ardane", "Corwin Hale"),
    ("Aldric Ardane", "Edda Marsh"),
    ("Aldric Ardane", "Isolde Ardane"),
    ("Aldric Ardane", "Maren Ardane"),
    ("Aldric Ardane", "Odette Voss"),
    ("Aldric Ardane", "Perrin Cole"),
    ("Aldric Ardane", "Quill Veyl"),
    ("Aldric Ardane", "Roderic Veyl"),
    ("Aldric Ardane", "Sister Gwenllian"),
    ("Aldric Ardane", "Tobias Wren"),
    ("Bram Stagg", "Cassia Veyl"),
    ("Bram Stagg", "Hadrian Pell"),
    ("Brother Anselm", "Brother Cadoc"),
    ("Brother Anselm", "Brother Hilarion"),
    ("Brother Cadoc", "Brother Hilarion"),
    ("Brother Cadoc", "Sister Berenice"),
    ("Brother Cadoc", "Sister Gwenllian"),
    ("Brother Emeric", "Brother Hilarion"),
    ("Brother Emeric", "Dorothea Ash"),
    ("Brother Emeric", "Maren Ardane"),
    ("Brother Emeric", "Odette Voss"),
    ("Brother Emeric", "Prior Fulbert"),
    ("Brother Emeric", "Sister Delphine"),
    ("Brother Emeric", "Sister Gwenllian"),
    ("Brother Hilarion", "Sister Berenice"),
    ("Brother Hilarion", "Sister Gwenllian"),
    ("Brother Hilarion", "Tobias Wren"),
    ("Cassia Veyl", "Dorothea Ash"),
    ("Cassia Veyl", "Fitch Barlow"),
    ("Cassia Veyl", "Garrick Lowe"),
    ("Cassia Veyl", "Hadrian Pell"),
    ("Cassia Veyl", "Lyra Fenn"),
    ("Cassia Veyl", "Mirela Dunn"),
    ("Cassia Veyl", "Nell Pickett"),
    ("Cassia Veyl", "Odette Voss"),
    ("Cassia Veyl", "Roderic Veyl"),
    ("Cassia Veyl", "Sabine Thorne"),
    ("Corwin Hale", "Edda Marsh"),
    ("Corwin Hale", "Isolde Ardane"),
    ("Corwin Hale", "Odette Voss"),
    ("Dorothea Ash", "Jory Penn"),
    ("Dorothea Ash", "Nell Pickett"),
    ("Fitch Barlow", "Hob Marlow"),
    ("Fitch Barlow", "Mirela Dunn"),
    ("Garrick Lowe", "Mirela Dunn"),
    ("Hadrian Pell", "Mirela Dunn"),
    ("Hadrian Pell", "Odette Voss"),
    ("Hadrian Pell", "Perrin Cole"),
    ("Hadrian Pell", "Quill Veyl"),
    ("Hob Marlow", "Jory Penn"),
    ("Hob Marlow", "Nell Pickett"),
    ("Hob Marlow", "Osric Tam"),
    ("Isolde Ardane", "Maren Ardane"),
    ("Lyra Fenn", "Maren Ardane"),
    ("Lyra Fenn", "Perrin Cole"),
    ("Lyra Fenn", "Tobias Wren"),
    ("Mirela Dunn", "Roderic Veyl"),
    ("Nell Pickett", "Osric Tam"),
    ("Odette Voss", "Prior Fulbert"),
    ("Odette Voss", "Quill Veyl"),
    ("Osric Tam", "Wilhelmina Joss"),
    ("Prior Fulbert", "Sister Delphine"),
    ("Prior Fulbert", "Sister Gwenllian"),
    ("Sister Berenice", "Sister Delphine"),
    ("Sister Delphine", "Sister Gwenllian"),
]
df = pd.DataFrame(scenes, columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(group_of)
df[TARGET_GROUP] = df[TARGET].map(group_of)

# Plot
np.random.seed(42)
ends = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis([NODE, GROUP], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis([NODE, GROUP], axis=1),
    ]
)
nodes = ends.drop_duplicates(NODE).sort_values([GROUP, NODE], kind="stable").reset_index(drop=True)
n = len(nodes)
group_names = list(dict.fromkeys(df[SOURCE_GROUP].tolist() + df[TARGET_GROUP].tolist()))
row_of = {node: row for row, node in enumerate(nodes[NODE])}
edge_rows = [(row_of[s], row_of[t]) for s, t in zip(df[SOURCE], df[TARGET], strict=True)]
nodes[LINKS] = np.bincount(np.array(edge_rows).ravel(), minlength=n)
is_bridge = (df[SOURCE_GROUP] != df[TARGET_GROUP]).fillna(False).to_numpy(dtype=bool)

# Canvas geometry: the plot area is W x H px and the axes run in px, so x and y share one scale
FIG = 600
MARGIN = {"l": 20, "r": 20, "t": 50, "b": 100}
W = FIG - MARGIN["l"] - MARGIN["r"]
H = FIG - MARGIN["t"] - MARGIN["b"]
radius = (10 + nodes[LINKS].to_numpy() * 2) / 2 + 1  # marker radius plus its outline
EDGE_CLEAR = 4  # px between a node and a line that does not join it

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

# Fit the layout to the plot area (px), then settle clashes: no node touches another node,
# and no line runs through a node it does not join
lo = radius.max() + 6
positions = (positions - positions.min(axis=0)) / (positions.max(axis=0) - positions.min(axis=0) + 1e-6)
positions = lo + positions * np.array([W - 2 * lo, H - 2 * lo])
for _ in range(400):
    push = np.zeros((n, 2))
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    overlap = np.triu(radius[:, None] + radius[None, :] + 4 - dist, k=1)
    pair = 0.5 * np.maximum(overlap, 0)[:, :, None] * diff / dist[:, :, None]
    push += pair.sum(axis=1) - pair.sum(axis=0)
    for src, tgt in edge_rows:
        a, seg = positions[src], positions[tgt] - positions[src]
        t = np.clip((positions - a) @ seg / np.dot(seg, seg), 0, 1)
        away = positions - (a + t[:, None] * seg)
        dist = np.maximum(np.linalg.norm(away, axis=1), 0.01)
        deficit = radius + EDGE_CLEAR - dist
        deficit[[src, tgt]] = 0
        move = np.maximum(deficit, 0)[:, None] * away / dist[:, None]
        push += 0.6 * move
        push[src] -= 0.15 * move.sum(axis=0)
        push[tgt] -= 0.15 * move.sum(axis=0)
    positions = np.clip(positions + push, lo, [W - lo, H - lo])
pos = dict(zip(nodes[NODE], positions, strict=True))

fig = go.Figure()

# Scene lines within a group: thin, quieter than the nodes, still clearly visible in both themes
for bridge in (False, True):
    xs, ys = [], []
    for (src, tgt), cross in zip(edge_rows, is_bridge, strict=True):
        if cross == bridge:
            xs.extend([positions[src][0], positions[tgt][0], None])
            ys.extend([positions[src][1], positions[tgt][1], None])
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={
                "width": 1.8 if bridge else 1.5,
                "color": INK_MUTED if bridge else INK_SOFT,
                "dash": "dot" if bridge else "solid",
            },
            opacity=0.9 if bridge else 0.6,
            hoverinfo="none",
            name="Across groups" if bridge else "Scene within a group",
            showlegend=bridge,
            legendrank=2000,
        )
    )

# Node traces: one per group for legend grouping
for group_idx, group_name in enumerate(group_names):
    members = nodes[nodes[GROUP] == group_name]
    fig.add_trace(
        go.Scatter(
            x=[pos[name][0] for name in members[NODE]],
            y=[pos[name][1] for name in members[NODE]],
            mode="markers",
            marker={
                "size": 10 + members[LINKS] * 2,
                "color": IMPRINT_PALETTE[group_idx],
                "line": {"width": 2, "color": PAGE_BG},
                "opacity": 0.95,
            },
            name=group_name,
            text=[
                f"<b>{name}</b><br>Group: {group_name}<br>Links: {links}"
                for name, links in zip(members[NODE], members[LINKS], strict=True)
            ],
            hoverinfo="text",
        )
    )

title_str = "network-force-directed · python · plotly · anyplot.ai"
n_chars = len(title_str)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(round(16 * ratio), 11)

# Names of the best-connected quarter, each beside its node, in the free spot nearest to it
LABEL_FONT = 12
LABEL_H = LABEL_FONT * 1.3
edge_samples = np.array(
    [positions[s] + t * (positions[e] - positions[s]) for s, e in edge_rows for t in np.linspace(0, 1, 60)]
)
hubs = nodes.sort_values(LINKS, ascending=False, kind="stable").head(n // 4)
directions = [(1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)]
name_annotations = []
placed = []
for hub in hubs[NODE]:
    x, y = pos[hub]
    r = radius[row_of[hub]]
    half_w = 0.5 * LABEL_FONT * 0.56 * len(hub) + 3
    half_h = LABEL_H / 2 + 1
    best, best_cost = None, np.inf
    for gap in (2, 4, 7, 11):
        for ux, uy in directions:
            cx = x + ux * (r + gap) + np.sign(ux) * half_w * (abs(ux) > 0.3)
            cy = y + uy * (r + gap) + np.sign(uy) * half_h * (abs(uy) > 0.3)
            near_x = np.clip(positions[:, 0], cx - half_w, cx + half_w)
            near_y = np.clip(positions[:, 1], cy - half_h, cy + half_h)
            node_hits = np.sum(np.hypot(positions[:, 0] - near_x, positions[:, 1] - near_y) < radius + 5)
            others = np.arange(n) != row_of[hub]
            stray = np.sum(np.hypot(positions[:, 0] - near_x, positions[:, 1] - near_y)[others] < radius[others] + 12)
            edge_hits = np.sum(
                (np.abs(edge_samples[:, 0] - cx) < half_w + 2) & (np.abs(edge_samples[:, 1] - cy) < half_h + 2)
            )
            label_hits = sum(abs(cx - px) < half_w + pw and abs(cy - py) < half_h + ph for px, py, pw, ph in placed)
            outside = cx - half_w < 0 or cx + half_w > W or cy - half_h < 0 or cy + half_h > H
            cost = (
                1000 * (node_hits + label_hits + outside)
                + 300 * stray
                + edge_hits * 1.5
                + gap * 2.0
                + 6 * (ux * uy != 0)
            )
            if cost < best_cost:
                best, best_cost = (cx, cy), cost
    placed.append((*best, half_w, half_h))
    name_annotations.append(
        {
            "xref": "x",
            "yref": "y",
            "x": best[0],
            "y": best[1],
            "text": hub,
            "showarrow": False,
            "font": {"size": LABEL_FONT, "color": INK, "family": "Arial"},
            "xanchor": "center",
            "yanchor": "middle",
        }
    )

caption = {
    "xref": "paper",
    "yref": "paper",
    "x": 0.5,
    "y": -(MARGIN["b"] - 32) / H,
    "text": "Line = both appear in the same scene · node size = number of links",
    "showarrow": False,
    "font": {"size": 12, "color": INK_SOFT, "family": "Arial"},
    "xanchor": "center",
    "yanchor": "top",
}

fig.update_layout(
    autosize=False,
    title={"text": title_str, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [0, W], "constrain": "domain"},
    yaxis={
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "range": [0, H],
        "scaleanchor": "x",
        "scaleratio": 1,
        "constrain": "domain",
    },
    legend={
        "orientation": "h",
        "font": {"size": 10, "color": INK_SOFT},
        "entrywidthmode": "pixels",
        "entrywidth": 84,
        "x": 0.5,
        "y": -6 / H,
        "xanchor": "center",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
    annotations=[*name_annotations, caption],
    margin={**MARGIN, "pad": 0},
)

fig.write_image(f"plot-{THEME}.png", width=FIG, height=FIG, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
