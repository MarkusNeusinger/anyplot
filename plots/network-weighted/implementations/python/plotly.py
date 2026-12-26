"""anyplot.ai
network-weighted: Weighted Network Graph with Edge Thickness
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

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

# Imprint palette: all eight positions, one per node group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYOUT_SEED = 7  # fixes the start of the force-directed layout
LAYOUT_STEPS = 250  # iterations of the spring layout
CANVAS_W, CANVAS_H = 800, 450  # figure size in px; the PNG is saved at 4x
MARGIN = {"l": 40, "r": 40, "t": 44, "b": 96}  # the bottom margin holds the key
GAP_NODE = 16  # smallest clear space between two node discs, px
GAP_EDGE = 10  # smallest clear space between a node disc and a foreign edge, px
PAD_X, PAD_Y = 66, 26  # space kept free around the network for its labels, px
LABEL_PX = 5.4  # estimated width of one label character at 10 px, px
LABEL_H = 12  # estimated height of one label line, px


def closest_on_segment(p, a, b):
    """Return the point of the segment a-b that lies closest to p."""
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return a + t * ab


# Columns: set these to your table's column names
AIRPORT_A = "Airport A"  # role: source
AIRPORT_B = "Airport B"  # role: target
FLIGHTS = "Flights per week"  # role: weight
GROUP_A = "Group A"  # role: source_group
GROUP_B = "Group B"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("flights.csv")
MAIN, CORAL, VOLCANO = "Main Island", "Coral Isles", "Volcano Isles"
airport_group = {
    "Port Halden": MAIN,
    "Kestrel Bay": MAIN,
    "Marrow Field": MAIN,
    "Ostra": MAIN,
    "Linden Cross": MAIN,
    "Tavish": MAIN,
    "Pearl Atoll": CORAL,
    "Sandmere": CORAL,
    "Wren Cay": CORAL,
    "Opal Reef": CORAL,
    "Tarn Key": CORAL,
    "Cinder Point": VOLCANO,
    "Mount Ashby": VOLCANO,
    "Basalt Quay": VOLCANO,
    "Fumarole": VOLCANO,
}
routes = [
    ("Port Halden", "Kestrel Bay", 98),
    ("Port Halden", "Pearl Atoll", 87),
    ("Port Halden", "Cinder Point", 79),
    ("Port Halden", "Marrow Field", 42),
    ("Port Halden", "Ostra", 36),
    ("Kestrel Bay", "Linden Cross", 31),
    ("Kestrel Bay", "Tavish", 24),
    ("Marrow Field", "Linden Cross", 19),
    ("Ostra", "Tavish", 15),
    ("Linden Cross", "Tavish", 9),
    ("Pearl Atoll", "Sandmere", 46),
    ("Pearl Atoll", "Wren Cay", 33),
    ("Pearl Atoll", "Opal Reef", 28),
    ("Sandmere", "Wren Cay", 21),
    ("Opal Reef", "Tarn Key", 17),
    ("Wren Cay", "Tarn Key", 11),
    ("Sandmere", "Opal Reef", 6),
    ("Cinder Point", "Mount Ashby", 44),
    ("Cinder Point", "Basalt Quay", 27),
    ("Cinder Point", "Fumarole", 12),
    ("Mount Ashby", "Basalt Quay", 22),
    ("Basalt Quay", "Fumarole", 8),
    ("Kestrel Bay", "Sandmere", 14),
    ("Tavish", "Tarn Key", 4),
    ("Mount Ashby", "Opal Reef", 10),
    ("Ostra", "Basalt Quay", 5),
]
df = pd.DataFrame(routes, columns=[AIRPORT_A, AIRPORT_B, FLIGHTS])
df[GROUP_A] = df[AIRPORT_A].map(airport_group)
df[GROUP_B] = df[AIRPORT_B].map(airport_group)

# Plot: reads only df and the constants above
# One line per pair of airports, with the flights of both directions summed
pair_lo = df[[AIRPORT_A, AIRPORT_B]].min(axis=1)
pair_hi = df[[AIRPORT_A, AIRPORT_B]].max(axis=1)
pairs = df.groupby([pair_lo.rename("lo"), pair_hi.rename("hi")], sort=False)[FLIGHTS].sum().reset_index()

nodes = list(pd.unique(df[[AIRPORT_A, AIRPORT_B]].to_numpy().ravel()))
node_idx = {name: i for i, name in enumerate(nodes)}
src = pairs["lo"].map(node_idx).to_numpy()
dst = pairs["hi"].map(node_idx).to_numpy()
weights = pairs[FLIGHTS].to_numpy(dtype=float)
w_min, w_max = weights.min(), weights.max()

# Each airport belongs to the group of the rows it appears in
node_group = pd.concat(
    [
        df[[AIRPORT_A, GROUP_A]].set_axis(["airport", "group"], axis=1),
        df[[AIRPORT_B, GROUP_B]].set_axis(["airport", "group"], axis=1),
    ]
).drop_duplicates("airport")
node_group = node_group.set_index("airport")["group"].reindex(nodes)
groups = list(pd.unique(node_group))
group_color = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}

# Total flights of an airport: the sum over all pairs it belongs to
degree = np.zeros(len(nodes))
np.add.at(degree, src, weights)
np.add.at(degree, dst, weights)

# Edge widths and node sizes (px) follow the data linearly
edge_width = 1.2 + weights / w_max * 8.8
node_size = 10 + degree / degree.max() * 22
radius = node_size / 2

plot_w = CANVAS_W - MARGIN["l"] - MARGIN["r"]
plot_h = CANVAS_H - MARGIN["t"] - MARGIN["b"]

# Force-directed layout (Fruchterman-Reingold): heavier edges pull their nodes closer
rng = np.random.default_rng(LAYOUT_SEED)
pos = rng.random((len(nodes), 2)) * 2 - 1
k = 0.5
for step in range(LAYOUT_STEPS):
    disp = np.zeros_like(pos)
    for i in range(len(nodes)):
        diff = pos[i] - pos
        dist = np.maximum(np.sqrt((diff**2).sum(axis=1)), 0.01)
        rep = k**2 / dist
        rep[i] = 0
        disp[i] += (diff * rep[:, None]).sum(axis=0)
    for a, b, w in zip(src, dst, weights, strict=True):
        diff = pos[b] - pos[a]
        dist = np.sqrt((diff**2).sum())
        if dist > 0.01:
            pull = diff / dist * dist**2 / k * (1 + 2 * w / w_max)
            disp[a] += pull
            disp[b] -= pull
    length = np.maximum(np.sqrt((disp**2).sum(axis=1)), 0.01)
    pos += disp / length[:, None] * (0.1 * (1 - step / LAYOUT_STEPS) + 0.005)  # cooling

# Stretch the layout over the whole plot area, in px
lo, hi = pos.min(axis=0), pos.max(axis=0)
pos = (pos - lo) / np.maximum(hi - lo, 1e-9)
pos = np.column_stack([PAD_X + pos[:, 0] * (plot_w - 2 * PAD_X), PAD_Y + pos[:, 1] * (plot_h - 2 * PAD_Y)])

# Relaxation: keep nodes apart and every edge clear of the nodes it does not join
for _ in range(400):
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            diff = pos[i] - pos[j]
            dist = max(np.hypot(*diff), 1e-6)
            need = radius[i] + radius[j] + GAP_NODE
            if dist < need:
                shift = diff / dist * (need - dist) / 2
                pos[i] += shift
                pos[j] -= shift
    for a, b, ew in zip(src, dst, edge_width, strict=True):
        for n in range(len(nodes)):
            if n in (a, b):
                continue
            q = closest_on_segment(pos[n], pos[a], pos[b])
            diff = pos[n] - q
            dist = max(np.hypot(*diff), 1e-6)
            need = radius[n] + ew / 2 + GAP_EDGE
            if dist < need:
                u = diff / dist
                pos[n] += u * (need - dist) * 0.6
                pos[a] -= u * (need - dist) * 0.2
                pos[b] -= u * (need - dist) * 0.2
    pos[:, 0] = np.clip(pos[:, 0], PAD_X, plot_w - PAD_X)
    pos[:, 1] = np.clip(pos[:, 1], PAD_Y, plot_h - PAD_Y)

# Labels: each takes the slot around its node that touches the fewest edges, nodes and labels
slots = [
    ("middle right", 1, 0),
    ("top right", 1, 1),
    ("top center", 0, 1),
    ("top left", -1, 1),
    ("middle left", -1, 0),
    ("bottom left", -1, -1),
    ("bottom center", 0, -1),
    ("bottom right", 1, -1),
]
t_line = np.linspace(0, 1, 80)[:, None]
edge_pts = [pos[a] + t_line * (pos[b] - pos[a]) for a, b in zip(src, dst, strict=True)]
label_w = np.array([len(n) * LABEL_PX for n in nodes])
label_rect = [None] * len(nodes)
label_slot = [slots[0]] * len(nodes)
for _ in range(3):
    for n in np.argsort(-degree):
        best = None
        for slot in slots:
            _, ax, ay = slot
            gx = radius[n] * (1 if ax == 0 else 0.75) + 3
            gy = radius[n] * (1 if ay == 0 else 0.75) + 3
            x0 = pos[n, 0] + gx if ax > 0 else pos[n, 0] - gx - label_w[n] if ax < 0 else pos[n, 0] - label_w[n] / 2
            y0 = pos[n, 1] + gy if ay > 0 else pos[n, 1] - gy - LABEL_H if ay < 0 else pos[n, 1] - LABEL_H / 2
            rect = (x0, y0, x0 + label_w[n], y0 + LABEL_H)
            cost = 0.0
            for pts, ew in zip(edge_pts, edge_width, strict=True):
                m = ew / 2 + 2
                cost += (
                    (pts[:, 0] > rect[0] - m)
                    & (pts[:, 0] < rect[2] + m)
                    & (pts[:, 1] > rect[1] - m)
                    & (pts[:, 1] < rect[3] + m)
                ).sum()
            for o in range(len(nodes)):
                cx = np.clip(pos[o, 0], rect[0], rect[2])
                cy = np.clip(pos[o, 1], rect[1], rect[3])
                if o != n and np.hypot(pos[o, 0] - cx, pos[o, 1] - cy) < radius[o] + 2:
                    cost += 500
                if label_rect[o] is not None and o != n:
                    r2 = label_rect[o]
                    if rect[0] < r2[2] + 3 and rect[2] > r2[0] - 3 and rect[1] < r2[3] + 2 and rect[3] > r2[1] - 2:
                        cost += 500
            if rect[0] < 0 or rect[2] > plot_w or rect[1] < 0 or rect[3] > plot_h:
                cost += 800
            cost += 0.01 * slots.index(slot)
            if best is None or cost < best[0]:
                best = (cost, slot, rect)
        label_slot[n], label_rect[n] = best[1], best[2]

# Edges: one trace per pair, with hover points along the whole line
fig = go.Figure()
t_hover = np.linspace(0, 1, 25)
for a, b, w, ew in zip(src, dst, weights, edge_width, strict=True):
    fig.add_trace(
        go.Scatter(
            x=pos[a, 0] + t_hover * (pos[b, 0] - pos[a, 0]),
            y=pos[a, 1] + t_hover * (pos[b, 1] - pos[a, 1]),
            mode="lines",
            line={"width": ew, "color": INK_MUTED},
            hoverinfo="text",
            text=f"<b>{nodes[a]} ↔ {nodes[b]}</b><br>{w:.0f} flights per week",
            hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_MUTED, "font": {"color": INK, "size": 12}},
            showlegend=False,
        )
    )

# Nodes: opaque discs in their group color, labels beside them
fig.add_trace(
    go.Scatter(
        x=pos[:, 0],
        y=pos[:, 1],
        mode="markers+text",
        marker={
            "size": node_size,
            "color": [group_color[g] for g in node_group],
            "opacity": 1,
            "line": {"width": 1.5, "color": PAGE_BG},
        },
        text=nodes,
        textposition=[s[0] for s in label_slot],
        textfont={"size": 10, "color": INK},
        cliponaxis=False,
        hoverinfo="text",
        hovertext=[
            f"<b>{n}</b><br>{g}<br>{d:.0f} flights per week" for n, g, d in zip(nodes, node_group, degree, strict=True)
        ],
        hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_MUTED, "font": {"color": INK, "size": 12}},
        showlegend=False,
    )
)

# Key below the network: three numbered sample lines, the groups and what node size means
key_w, key_h, key_gap = 540, 66, 8
key_x = (plot_w - key_w) / 2
key_shapes = [
    {
        "type": "rect",
        "xref": "paper",
        "yref": "paper",
        "xsizemode": "pixel",
        "ysizemode": "pixel",
        "xanchor": key_x / plot_w,
        "yanchor": -key_gap / plot_h,
        "x0": 0,
        "x1": key_w,
        "y0": 0,
        "y1": -key_h,
        "fillcolor": ELEVATED_BG,
        "line": {"color": INK_MUTED, "width": 1},
    }
]
key_text = []


def key_label(x_px, y_px, text, bold=False):
    """Add a text of the key; x from the key's left edge, y down from its top edge."""
    key_text.append(
        {
            "xref": "paper",
            "yref": "paper",
            "x": (key_x + x_px) / plot_w,
            "y": -(key_gap + y_px) / plot_h,
            "text": f"<b>{text}</b>" if bold else text,
            "showarrow": False,
            "xanchor": "left",
            "yanchor": "middle",
            "font": {"size": 10, "color": INK},
        }
    )


row1, row2 = 20, 47
key_label(16, row1, FLIGHTS, bold=True)
x_cursor = 16 + len(FLIGHTS) * LABEL_PX + 24
for value in np.linspace(w_min, w_max, 3):
    line_w = 1.2 + value / w_max * 8.8
    key_shapes.append(
        {
            "type": "line",
            "xref": "paper",
            "yref": "paper",
            "xsizemode": "pixel",
            "ysizemode": "pixel",
            "xanchor": (key_x + x_cursor) / plot_w,
            "yanchor": -(key_gap + row1) / plot_h,
            "x0": 0,
            "x1": 44,
            "y0": 0,
            "y1": 0,
            "line": {"color": INK_MUTED, "width": line_w},
        }
    )
    key_label(x_cursor + 52, row1, f"{value:.0f}")
    x_cursor += 52 + 22 + 30
x_cursor = 16
for g in groups:
    key_shapes.append(
        {
            "type": "circle",
            "xref": "paper",
            "yref": "paper",
            "xsizemode": "pixel",
            "ysizemode": "pixel",
            "xanchor": (key_x + x_cursor + 6) / plot_w,
            "yanchor": -(key_gap + row2) / plot_h,
            "x0": -6,
            "x1": 6,
            "y0": -6,
            "y1": 6,
            "fillcolor": group_color[g],
            "line": {"color": PAGE_BG, "width": 1.5},
        }
    )
    key_label(x_cursor + 16, row2, g)
    x_cursor += 16 + len(g) * LABEL_PX + 22
key_label(x_cursor + 14, row2, f"Node size: all {FLIGHTS.lower()}")

axis = {"showgrid": False, "zeroline": False, "showticklabels": False, "title": "", "showline": False}
fig.update_layout(
    autosize=False,
    width=CANVAS_W,
    height=CANVAS_H,
    title={"text": "network-weighted · python · plotly · anyplot.ai", "font": {"size": 16, "color": INK}, "x": 0.5},
    xaxis={**axis, "range": [0, plot_w]},
    yaxis={**axis, "range": [0, plot_h]},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    hovermode="closest",
    shapes=key_shapes,
    annotations=key_text,
    margin=MARGIN,
)

fig.write_image(f"plot-{THEME}.png", width=CANVAS_W, height=CANVAS_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
