""" anyplot.ai
network-force-directed: Force-Directed Graph
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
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

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Character A"  # role: source
TARGET = "Character B"  # role: target
SOURCE_GROUP = "Group A"  # role: source_group
TARGET_GROUP = "Group B"  # role: target_group
NODE = "Character"  # role: extra
GROUP = "Group"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Invented novel: 32 characters in four groups who appear in the same scene, 66 pairs
groups = {
    "House Corvane": "Aldric Brannoc Celestine Dorwen Eadmund Fenella Godric Hesper Ilsabet",
    "House Maldry": "Jorund Kestrel Lysander Marguerite Nerys Oswin Perrin Quillon",
    "Gilded Heron inn": "Rowena Sabine Tobias Ulrich Vesna Wystan Xanthe",
    "Saint Oda abbey": "Yorick Zenobia Ambrose Bertha Cormac Dunstan Emeric Faustine",
}
scenes = [
    "Aldric-Brannoc Aldric-Celestine Aldric-Dorwen Aldric-Eadmund Aldric-Fenella Aldric-Godric Aldric-Hesper",
    "Aldric-Ilsabet Aldric-Rowena Aldric-Jorund Aldric-Yorick",
    "Brannoc-Celestine Celestine-Dorwen Dorwen-Eadmund Eadmund-Fenella Godric-Hesper Hesper-Ilsabet",
    "Brannoc-Ilsabet Fenella-Godric",
    "Jorund-Kestrel Jorund-Lysander Jorund-Marguerite Kestrel-Lysander Lysander-Nerys Marguerite-Nerys",
    "Nerys-Oswin Oswin-Perrin Perrin-Quillon Quillon-Jorund Kestrel-Marguerite Oswin-Quillon",
    "Rowena-Sabine Rowena-Tobias Rowena-Ulrich Rowena-Vesna Rowena-Wystan Rowena-Xanthe Rowena-Marguerite",
    "Rowena-Perrin Rowena-Yorick Rowena-Zenobia",
    "Sabine-Tobias Tobias-Ulrich Ulrich-Vesna Vesna-Wystan Wystan-Xanthe Sabine-Xanthe",
    "Yorick-Zenobia Yorick-Ambrose Zenobia-Ambrose Ambrose-Bertha Bertha-Cormac Cormac-Dunstan",
    "Dunstan-Emeric Emeric-Faustine Faustine-Yorick Zenobia-Cormac Ambrose-Dunstan",
    "Brannoc-Lysander Fenella-Tobias Godric-Faustine Nerys-Vesna Quillon-Cormac Ilsabet-Bertha",
    "Oswin-Dunstan Wystan-Emeric",
]
group_of = {name: group for group, names in groups.items() for name in names.split()}
df = pd.DataFrame([scene.split("-") for scene in " ".join(scenes).split()], columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(group_of)
df[TARGET_GROUP] = df[TARGET].map(group_of)

# Plot
nodes = (
    pd.concat(
        [
            df[[SOURCE, SOURCE_GROUP]].set_axis([NODE, GROUP], axis=1),
            df[[TARGET, TARGET_GROUP]].set_axis([NODE, GROUP], axis=1),
        ]
    )
    .dropna(subset=[NODE])
    .drop_duplicates(NODE, ignore_index=True)
)
n = len(nodes)
index = {name: i for i, name in enumerate(nodes[NODE])}
pairs = sorted(
    {
        tuple(sorted((index[s], index[t])))
        for s, t in zip(df[SOURCE], df[TARGET], strict=True)
        if pd.notna(s) and pd.notna(t) and s != t
    }
)
edge_idx = np.array(pairs)
m = len(edge_idx)
degree = np.bincount(edge_idx.ravel(), minlength=n)
sizes = 9 + 1.6 * degree  # marker diameter in px
radius = sizes / 2

# Geometry in px: the axes run from 0 to the plot width and height, so x and y share one scale
CANVAS = 600
MARGIN = {"l": 30, "r": 30, "t": 70, "b": 72}
W = CANVAS - MARGIN["l"] - MARGIN["r"]
H = CANVAS - MARGIN["t"] - MARGIN["b"]
LABEL_FONT = 11
label_nodes = np.argsort(-degree, kind="stable")[: max(1, round(n / 4))]
min_gap = 0.74 * np.sqrt(W * H / n)
low = radius[:, None] + 2
high = np.array([W, H]) - low
is_end = np.zeros((m, n), dtype=bool)
is_end[np.arange(m), edge_idx[:, 0]] = True
is_end[np.arange(m), edge_idx[:, 1]] = True
t_line = np.linspace(0, 1, 40)[None, :, None]
group_rows = [
    np.flatnonzero((nodes[GROUP] == g).fillna(False).to_numpy(dtype=bool)) for g in nodes[GROUP].dropna().unique()
]

best_score, best_pos, best_labels = None, None, None
for attempt in range(16):
    # Force-directed layout: Fruchterman-Reingold, seeded so every run gives the same picture
    rng = np.random.default_rng(42 + attempt)
    p = rng.random((n, 2))
    k = np.sqrt(1 / n)
    for it in range(300):
        delta = p[:, None, :] - p[None, :, :]
        dist = np.maximum(np.linalg.norm(delta, axis=2), 1e-3)
        disp = ((k * k / dist**2)[:, :, None] * delta).sum(axis=1)
        d_e = p[edge_idx[:, 0]] - p[edge_idx[:, 1]]
        pull = (np.maximum(np.linalg.norm(d_e, axis=1), 1e-3) / k)[:, None] * d_e
        np.add.at(disp, edge_idx[:, 0], -pull)
        np.add.at(disp, edge_idx[:, 1], pull)
        # Weak pull of every node toward the centre of its group, so each group stays in one place
        for g_rows in group_rows:
            disp[g_rows] -= 0.6 * (p[g_rows] - p[g_rows].mean(axis=0))
        step = np.maximum(np.linalg.norm(disp, axis=1), 1e-9)
        p += disp / step[:, None] * np.minimum(step, 0.1 * (1 - it / 300))[:, None]
    p = (p - p.min(axis=0)) / (p.max(axis=0) - p.min(axis=0) + 1e-9)
    pos = low + p * (high - low)

    # Room for the names: close nodes push each other apart, and every line pushes away a node it does not join
    for _ in range(120):
        before = pos.copy()
        delta = pos[:, None, :] - pos[None, :, :]
        dist = np.maximum(np.linalg.norm(delta, axis=2), 1e-6)
        np.fill_diagonal(dist, np.inf)
        pos = pos + ((delta / dist[:, :, None]) * (np.maximum(min_gap - dist, 0) / 2)[:, :, None]).sum(axis=1) * 0.5
        a, b = pos[edge_idx[:, 0]][:, None, :], pos[edge_idx[:, 1]][:, None, :]
        ab = b - a
        t = np.clip(((pos[None, :, :] - a) * ab).sum(axis=2) / (ab**2).sum(axis=2), 0, 1)
        away = pos[None, :, :] - (a + t[:, :, None] * ab)
        away_len = np.linalg.norm(away, axis=2)
        perp = np.concatenate([-ab[..., 1:], ab[..., :1]], axis=2) / np.linalg.norm(ab, axis=2)[:, :, None]
        away = np.where((away_len < 1e-6)[:, :, None], perp, away / np.maximum(away_len, 1e-6)[:, :, None])
        need = np.where(is_end, 0, np.maximum(radius[None, :] + 5 - away_len, 0))
        pos = np.clip(pos + (away * need[:, :, None]).sum(axis=0) * 0.5, low, high)
        if np.abs(pos - before).max() < 0.01:
            break

    # Clearance of each line from the nodes it does not join
    a, b = pos[edge_idx[:, 0]][:, None, :], pos[edge_idx[:, 1]][:, None, :]
    ab = b - a
    t = np.clip(((pos[None, :, :] - a) * ab).sum(axis=2) / (ab**2).sum(axis=2), 0, 1)
    clearance = np.where(is_end, np.inf, np.linalg.norm(pos[None, :, :] - (a + t[:, :, None] * ab), axis=2) - radius)
    samples = (a + t_line * ab).reshape(-1, 2)

    # Names beside their nodes: the nearest free side of each node, the node's own name always the closest
    labels = []
    boxes = []
    for i in label_nodes:
        text = str(nodes[NODE][i])
        w, h, g = 0.56 * LABEL_FONT * len(text) + 6, LABEL_FONT * 1.25 + 4, 3
        cx, cy, r = pos[i, 0], pos[i, 1], radius[i]
        o = 0.707 * r + g
        # (left, bottom, text anchors, the point the text is anchored at)
        options = [
            (cx - w / 2, cy + r + g, "center", "bottom", cx, cy + r + g),
            (cx - w / 2, cy - r - g - h, "center", "top", cx, cy - r - g),
            (cx + r + g, cy - h / 2, "left", "middle", cx + r + g, cy),
            (cx - r - g - w, cy - h / 2, "right", "middle", cx - r - g, cy),
            (cx + o, cy + o, "left", "bottom", cx + o, cy + o),
            (cx - o - w, cy + o, "right", "bottom", cx - o, cy + o),
            (cx + o, cy - o - h, "left", "top", cx + o, cy - o),
            (cx - o - w, cy - o - h, "right", "top", cx - o, cy - o),
        ]
        ranked = []
        for order, (x0, y0, xanchor, yanchor, ax, ay) in enumerate(options):
            x1, y1 = x0 + w, y0 + h
            gap_x = np.maximum(np.maximum(x0 - pos[:, 0], pos[:, 0] - x1), 0)
            gap_y = np.maximum(np.maximum(y0 - pos[:, 1], pos[:, 1] - y1), 0)
            to_node = np.hypot(gap_x, gap_y)
            own = to_node[i]
            others = np.arange(n) != i
            to_centre = np.hypot(pos[:, 0] - (x0 + x1) / 2, pos[:, 1] - (y0 + y1) / 2)
            own_centre = to_centre[i]
            free = (
                x0 >= 0
                and y0 >= 0
                and x1 <= W
                and y1 <= H
                and np.all(to_node[others] >= np.maximum(10 + radius[others], 1.25 * own + 3))
                and all(x0 > bx1 + 3 or x1 < bx0 - 3 or y0 > by1 + 3 or y1 < by0 - 3 for bx0, by0, bx1, by1 in boxes)
            )
            nearer = np.any(to_centre[others] < 1.25 * own_centre + 3)
            crossings = np.sum(
                (samples[:, 0] > x0) & (samples[:, 0] < x1) & (samples[:, 1] > y0) & (samples[:, 1] < y1)
            )
            ranked.append((not free, nearer, crossings, order, (x0, y0, x1, y1, xanchor, yanchor, ax, ay)))
        ranked.sort()
        x0, y0, x1, y1, xanchor, yanchor, ax, ay = ranked[0][-1]
        boxes.append((x0, y0, x1, y1))
        labels.append((text, xanchor, yanchor, ax, ay, ranked[0][0]))

    # Groups that sit together: mean distance of a node to the centre of its own group, as a share of the plot size
    spread = np.mean([np.linalg.norm(pos[g_rows] - pos[g_rows].mean(axis=0), axis=1).mean() for g_rows in group_rows])
    score = (-sum(label[5] for label in labels), min(clearance.min(), 5), -round(spread / np.sqrt(W * H), 2))
    if best_score is None or score > best_score:
        best_score, best_pos, best_labels = score, pos.copy(), labels
pos, labels = best_pos, best_labels

fig = go.Figure()

# One line per linked pair, quiet under the nodes
edge_x = np.column_stack([pos[edge_idx[:, 0], 0], pos[edge_idx[:, 1], 0], np.full(m, np.nan)]).ravel()
edge_y = np.column_stack([pos[edge_idx[:, 0], 1], pos[edge_idx[:, 1], 1], np.full(m, np.nan)]).ravel()
fig.add_trace(
    go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line={"width": 1.4, "color": INK_SOFT},
        opacity=0.55,
        hoverinfo="skip",
        showlegend=False,
    )
)

# One node trace per group; size = number of links, fully opaque so no line shows through a node
group_names = list(dict.fromkeys(nodes[GROUP].dropna()))
for g_idx, group_name in enumerate(group_names):
    rows = np.flatnonzero((nodes[GROUP] == group_name).fillna(False).to_numpy(dtype=bool))
    color = IMPRINT_PALETTE[g_idx % len(IMPRINT_PALETTE)]
    fig.add_trace(
        go.Scatter(
            x=pos[rows, 0],
            y=pos[rows, 1],
            mode="markers",
            marker={"size": sizes[rows], "color": color, "opacity": 1, "line": {"width": 2, "color": PAGE_BG}},
            customdata=np.column_stack([nodes[NODE].to_numpy()[rows], nodes[GROUP].to_numpy()[rows], degree[rows]]),
            hovertemplate="<b>%{customdata[0]}</b><br>Group: %{customdata[1]}<br>Links: %{customdata[2]}<extra></extra>",
            showlegend=False,
        )
    )
    # Legend entry with a fixed marker size (the node sizes vary)
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker={"size": 12, "color": color, "opacity": 1},
            name=group_name,
            hoverinfo="skip",
        )
    )

# Names of the best-connected quarter, beside their nodes
annotations = [
    {
        "x": x,
        "y": y,
        "xref": "x",
        "yref": "y",
        "text": text,
        "showarrow": False,
        "xanchor": xanchor,
        "yanchor": yanchor,
        "borderpad": 0,
        "bgcolor": "rgba(250,248,241,0.85)" if THEME == "light" else "rgba(26,26,23,0.85)",
        "font": {"size": LABEL_FONT, "color": INK, "family": "Arial"},
    }
    for text, xanchor, yanchor, x, y, _ in labels
]
annotations.append(
    {
        "xref": "paper",
        "yref": "paper",
        "x": 0.5,
        "y": -38 / H,
        "text": "Line = both appear in the same scene · node size = number of links",
        "showarrow": False,
        "font": {"size": 12, "color": INK_SOFT, "family": "Arial"},
        "xanchor": "center",
        "yanchor": "top",
    }
)

title_str = "network-force-directed · python · plotly · anyplot.ai"
n_chars = len(title_str)
title_fontsize = max(round(16 * (67 / n_chars if n_chars > 67 else 1.0)), 11)

fig.update_layout(
    autosize=False,
    width=CANVAS,
    height=CANVAS,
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
    },
    legend={
        "title": {"text": GROUP, "font": {"size": 12, "color": INK}, "side": "left"},
        "orientation": "h",
        "itemwidth": 30,
        "font": {"size": 11, "color": INK_SOFT},
        "x": 0.5,
        "y": -6 / H,
        "xanchor": "center",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    annotations=annotations,
    margin={**MARGIN, "pad": 0},
)

fig.write_image(f"plot-{THEME}.png", width=CANVAS, height=CANVAS, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
