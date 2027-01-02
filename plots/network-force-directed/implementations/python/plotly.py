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
LABEL_BG = "rgba(250,248,241,0.8)" if THEME == "light" else "rgba(26,26,23,0.8)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CHAR_A = "Character A"  # role: source
CHAR_B = "Character B"  # role: target
GROUP_A = "Group A"  # role: source_group
GROUP_B = "Group B"  # role: target_group
CHARACTER = "Character"  # role: extra
GROUP = "Group"  # role: extra
LINKS = "Links"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("scenes.csv")
# Invented novel: 32 characters in four groups, a pair when both appear in the same scene
rng = np.random.default_rng(10)
cast = {
    "House Ardane": [
        "Aldric Ardane",
        "Brenna Ardane",
        "Cedric Ardane",
        "Dorothea Ardane",
        "Edmund Hale",
        "Fenella Ardane",
        "Gareth Ardane",
        "Hilda Marsh",
        "Ivo Ardane",
    ],
    "House Valcourt": [
        "Isaure Valcourt",
        "Jerome Valcourt",
        "Katell Valcourt",
        "Lucien Valcourt",
        "Mirelle Valcourt",
        "Nicolas Vane",
        "Odile Valcourt",
        "Percival Roux",
        "Quentin Valcourt",
    ],
    "The Gilded Boar inn": [
        "Rosalind Pike",
        "Tobias Wren",
        "Ursula Cobb",
        "Wat Hollis",
        "Yara Finch",
        "Silas Bream",
        "Maud Tilling",
    ],
    "Saint Orrin's Abbey": [
        "Brother Anselm",
        "Sister Clemence",
        "Father Dunstan",
        "Brother Eadric",
        "Sister Fiora",
        "Brother Godfrey",
        "Abbot Lothar",
    ],
}
group_of = {name: group for group, members in cast.items() for name in members}
names = list(group_of)
leads = ["Aldric Ardane", "Isaure Valcourt"]
degree_cap = 8
pairs = []
links_of = dict.fromkeys(names, 0)


def add_pair(a, b):
    pairs.append((a, b))
    links_of[a] += 1
    links_of[b] += 1


# The two leads appear with 7 of their own group and 4 characters from other groups: 11 links each
for lead in leads:
    mates = [m for m in cast[group_of[lead]] if m != lead]
    others = [m for m in names if group_of[m] != group_of[lead] and m not in leads]
    for partner in [*rng.choice(mates, 7, replace=False), *rng.choice(others, 4, replace=False)]:
        add_pair(lead, str(partner))
# Everyone else: mostly scenes inside the own group, some across groups, up to 66 pairs
others = [m for m in names if m not in leads]
while len(pairs) < 66:
    a, b = rng.choice(others, 2, replace=False)
    a, b = str(a), str(b)
    same_group = group_of[a] == group_of[b]
    if (a, b) in pairs or (b, a) in pairs or max(links_of[a], links_of[b]) >= degree_cap:
        continue
    if same_group or rng.random() < 0.2:
        add_pair(a, b)
df = pd.DataFrame(pairs, columns=[CHAR_A, CHAR_B])
df[GROUP_A] = df[CHAR_A].map(group_of)
df[GROUP_B] = df[CHAR_B].map(group_of)

# Plot
nodes = pd.concat(
    [
        df[[CHAR_A, GROUP_A]].set_axis([CHARACTER, GROUP], axis=1),
        df[[CHAR_B, GROUP_B]].set_axis([CHARACTER, GROUP], axis=1),
    ]
)
nodes = nodes.drop_duplicates(CHARACTER).reset_index(drop=True)
n = len(nodes)
row_of = {name: row for row, name in enumerate(nodes[CHARACTER])}
src = df[CHAR_A].map(row_of).to_numpy()
tgt = df[CHAR_B].map(row_of).to_numpy()
adjacency = np.zeros((n, n))
adjacency[src, tgt] = adjacency[tgt, src] = 1
nodes[LINKS] = adjacency.sum(axis=1).astype(int)
group_names = list(dict.fromkeys(nodes[GROUP]))
group_index = dict(zip(group_names, range(len(group_names)), strict=True))
sizes = 8 + 1.3 * nodes[LINKS].to_numpy()
radius = sizes / 2 + 1
labelled = np.argsort(-nodes[LINKS].to_numpy(), kind="stable")[: max(1, round(n / 4))]

# Canvas in layout pixels: the data coordinates are pixels, so x and y share one scale
CANVAS = 600
MARGIN = {"l": 10, "r": 10, "t": 46, "b": 105}
W = CANVAS - MARGIN["l"] - MARGIN["r"]
H = CANVAS - MARGIN["t"] - MARGIN["b"]
FONT = 12
label_h = FONT + 6
label_w = 0.52 * FONT * nodes[CHARACTER].str.len().to_numpy() + 6
directions = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]

# Force-directed layout (Fruchterman-Reingold, seeded), several starts; keep the cleanest picture
best_score = np.inf
lead_rows = nodes.index[nodes[LINKS] == nodes[LINKS].max()]
for trial in range(max(10, 3000 // n)):
    start = np.random.default_rng(trial)
    p = start.random((n, 2)) * 2 - 1
    k = 0.5
    for it in range(250):
        delta = p[:, None, :] - p[None, :, :]
        dist = np.maximum(np.linalg.norm(delta, axis=2), 0.01)
        disp = (((k * k / dist**2) - adjacency * dist / k)[..., None] * delta).sum(axis=1) - 0.6 * p
        step = np.maximum(np.linalg.norm(disp, axis=1), 1e-9)
        p += disp / step[:, None] * np.minimum(step, 0.15 * (1 - it / 250))[:, None]
    lo, hi = p.min(axis=0), p.max(axis=0)
    px = (p - lo) / (hi - lo) * [W - 2 * 34, H - 2 * 30] + [34, 30]

    # Penalties: empty cells of a 3 x 3 grid over the canvas, nodes touching, a line passing behind a node it does not join
    gap = np.linalg.norm(px[:, None, :] - px[None, :, :], axis=2) - (radius[:, None] + radius[None, :])
    cells = np.unique(np.minimum((px / [W, H] * 3).astype(int), 2), axis=0)
    score = 60 * (9 - len(cells)) + 1000 * (np.count_nonzero(np.triu(gap < 4, 1)))
    samples = np.array(
        [px[a] + t * (px[b] - px[a]) for a, b in zip(src, tgt, strict=True) for t in np.linspace(0, 1, 40)]
    )
    for a, b in zip(src, tgt, strict=True):
        seg = px[b] - px[a]
        t = np.clip(((px - px[a]) @ seg) / (seg @ seg), 0, 1)
        off = np.linalg.norm(px - (px[a] + t[:, None] * seg), axis=1) - radius
        off[[a, b]] = np.inf
        score += 100 * np.count_nonzero(off < 3)

    if score >= best_score:
        continue  # labels only add penalties, so this layout cannot win

    # Names beside the best-connected nodes: the free spot next to the node that crosses the fewest lines
    placed, rects = [], []
    for i in labelled:
        options = []
        for dx, dy in directions:
            for pad in (3, 6, 10, 16, 24):
                d = (radius[i] + pad) * (0.75 if dx and dy else 1)
                ax, ay = px[i] + [dx * d, dy * d]
                x0 = ax if dx > 0 else ax - label_w[i] if dx < 0 else ax - label_w[i] / 2
                y0 = ay if dy > 0 else ay - label_h if dy < 0 else ay - label_h / 2
                if x0 < 2 or y0 < 2 or x0 + label_w[i] > W - 2 or y0 + label_h > H - 2:
                    continue
                near_x = np.maximum.reduce([x0 - px[:, 0], np.zeros(n), px[:, 0] - x0 - label_w[i]])
                near_y = np.maximum.reduce([y0 - px[:, 1], np.zeros(n), px[:, 1] - y0 - label_h])
                clearance = np.hypot(near_x, near_y) - radius
                clearance[i] = np.inf
                if clearance.min() < (10 if i in lead_rows else 3):
                    continue
                if any(
                    x0 < rx + rw + 4 and rx < x0 + label_w[i] + 4 and y0 < ry + rh + 4 and ry < y0 + label_h + 4
                    for rx, ry, rw, rh in rects
                ):
                    continue
                on_line = np.count_nonzero(
                    (samples[:, 0] > x0 - 1)
                    & (samples[:, 0] < x0 + label_w[i] + 1)
                    & (samples[:, 1] > y0 - 1)
                    & (samples[:, 1] < y0 + label_h + 1)
                )
                options.append((on_line + pad * 3, x0, y0, ax, ay, dx, dy))
        if options:
            cost, x0, y0, ax, ay, dx, dy = min(options)
            rects.append((x0, y0, label_w[i], label_h))
            placed.append((i, ax, ay, dx, dy))
            score += cost
        else:
            score += 5000
    if score < best_score:
        best_score, best_px, best_labels = score, px, placed
    if score < 60:
        break
px = best_px

# Lines: one trace, visible on both page colors but quieter than the nodes
line_x, line_y = [], []
for a, b in zip(src, tgt, strict=True):
    line_x += [px[a, 0], px[b, 0], None]
    line_y += [px[a, 1], px[b, 1], None]

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=line_x,
        y=line_y,
        mode="lines",
        line={"width": 1.5, "color": INK_SOFT},
        opacity=0.5,
        hoverinfo="skip",
        showlegend=False,
    )
)

# One node trace per group, so the legend names the groups
for group in group_names:
    rows = np.flatnonzero(nodes[GROUP].to_numpy() == group)
    fig.add_trace(
        go.Scatter(
            x=px[rows, 0],
            y=px[rows, 1],
            mode="markers",
            marker={
                "size": sizes[rows],
                "color": IMPRINT_PALETTE[group_index[group]],
                "line": {"width": 1.5, "color": PAGE_BG},
            },
            name=group,
            customdata=nodes.loc[rows, [CHARACTER, GROUP, LINKS]].to_numpy(),
            hovertemplate="<b>%{customdata[0]}</b><br>"
            + GROUP
            + ": %{customdata[1]}<br>"
            + LINKS
            + ": %{customdata[2]}<extra></extra>",
        )
    )

# Names of the best-connected quarter, plain text beside their node
annotations = [
    {
        "x": ax,
        "y": ay,
        "text": nodes.loc[i, CHARACTER],
        "showarrow": False,
        "font": {"size": FONT, "color": INK, "family": "Arial"},
        "bgcolor": LABEL_BG,
        "borderpad": 2,
        "xanchor": "left" if dx > 0 else "right" if dx < 0 else "center",
        "yanchor": "bottom" if dy > 0 else "top" if dy < 0 else "middle",
    }
    for i, ax, ay, dx, dy in best_labels
]
annotations.append(
    {
        "xref": "paper",
        "yref": "paper",
        "x": 0.5,
        "y": -(MARGIN["b"] - 8) / H,
        "text": "Line = both appear in the same scene · node size = number of links",
        "showarrow": False,
        "font": {"size": 12, "color": INK_SOFT, "family": "Arial"},
        "xanchor": "center",
        "yanchor": "bottom",
    }
)

fig.update_layout(
    autosize=False,
    width=CANVAS,
    height=CANVAS,
    title={
        "text": "network-force-directed · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={"visible": False, "range": [0, W], "constrain": "domain"},
    yaxis={"visible": False, "range": [0, H], "scaleanchor": "x", "scaleratio": 1, "constrain": "domain"},
    legend={
        "orientation": "h",
        "font": {"size": 12, "color": INK_SOFT},
        "xref": "container",
        "yref": "container",
        "x": 0.5,
        "y": 30 / CANVAS,
        "xanchor": "center",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
    annotations=annotations,
    margin={**MARGIN},
)

fig.write_image(f"plot-{THEME}.png", width=CANVAS, height=CANVAS, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
