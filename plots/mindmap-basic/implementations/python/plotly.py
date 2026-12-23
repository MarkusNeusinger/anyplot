""" anyplot.ai
mindmap-basic: Mind Map with Colored Branches
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per main branch, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WIDTH, HEIGHT = 800, 450
MARGIN = {"l": 24, "r": 24, "t": 56, "b": 14}
FONT_SIZES = [15, 13, 11, 10]  # center, main branch, idea, detail (deeper levels reuse the last)
LINE_WIDTHS = [12, 7.5, 4.0, 2.2]  # line width at each depth, thinning outward
GAPS = [0, 42, 26, 22]  # horizontal room for the curve that leads into each depth
CHAR_W = 0.52  # average glyph width as a share of the font size
BRANCH_GAP = 0.7  # extra empty slots between two main branches on one side


def ribbon(x0, y0, x1, y1, w0, w1, n=80):
    """Outline of an S-curve from (x0, y0) to (x1, y1) whose width tapers from w0 to w1."""
    t = np.linspace(0, 1, n)
    xm = (x0 + x1) / 2
    bx = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * xm + 3 * (1 - t) * t**2 * xm + t**3 * x1
    by = (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * y0 + 3 * (1 - t) * t**2 * y1 + t**3 * y1
    dx, dy = np.gradient(bx), np.gradient(by)
    length = np.hypot(dx, dy) + 1e-9
    half = (w0 + (w1 - w0) * t) / 2
    nx, ny = -dy / length * half, dx / length * half
    xs = np.concatenate([bx + nx, (bx - nx)[::-1], [bx[0] + nx[0]]])
    ys = np.concatenate([by + ny, (by - ny)[::-1], [by[0] + ny[0]]])
    return list(xs) + [None], list(ys) + [None]


def font_at(d):
    return FONT_SIZES[min(d, len(FONT_SIZES) - 1)]


def width_at(d):
    return LINE_WIDTHS[min(d, len(LINE_WIDTHS) - 1)]


# Columns: set these to your table's column names
NODE = "Node"  # role: node
PARENT = "Parent"  # role: parent
LABEL = "Idea"  # role: label
SIBLING_ORDER = "Order"  # role: sibling_order

# Data: replace this block with your own table, for example df = pd.read_csv("mindmap.csv")
rows = [
    ("aquarium", None, "Set up a home aquarium", None),
    ("tank", "aquarium", "Tank", 1),
    ("size", "tank", "120 L tank", 1),
    ("stand", "tank", "Sturdy stand", 2),
    ("lid", "tank", "Glass lid", 3),
    ("backdrop", "tank", "Backdrop", 4),
    ("water", "aquarium", "Water", 2),
    ("cycling", "water", "Cycling", 1),
    ("test_kit", "cycling", "Test kit", 1),
    ("bacteria", "cycling", "Bacteria", 2),
    ("conditioner", "water", "Conditioner", 2),
    ("water_change", "water", "Weekly change", 3),
    ("fish", "aquarium", "Animals", 3),
    ("community", "fish", "Community", 1),
    ("tetras", "community", "Neon tetras", 1),
    ("corydoras", "community", "Corydoras", 2),
    ("shrimp", "fish", "Shrimp", 2),
    ("quarantine", "fish", "Quarantine", 3),
    ("plants", "aquarium", "Plants", 4),
    ("java_fern", "plants", "Java fern", 1),
    ("anubias", "plants", "Anubias", 2),
    ("floaters", "plants", "Floaters", 3),
    ("substrate", "plants", "Aquasoil", 4),
    ("gear", "aquarium", "Gear", 5),
    ("filter", "gear", "Filter", 1),
    ("heater", "gear", "Heater", 2),
    ("light", "gear", "LED light", 3),
    ("air_pump", "gear", "Air pump", 4),
    ("budget", "aquarium", "Budget", 6),
    ("setup_cost", "budget", "Setup cost", 1),
    ("livestock", "budget", "Livestock", 2),
    ("running", "budget", "Running cost", 3),
]
df = pd.DataFrame(rows, columns=[NODE, PARENT, LABEL, SIBLING_ORDER])

# Plot: reads only df and the constants above
ids = df[NODE].astype(str).tolist()
labels = dict(zip(ids, df[LABEL].fillna(df[NODE]).astype(str), strict=True))
raw_parent = df[PARENT].astype(object).where(df[PARENT].notna(), None)
parent_of = {n: (None if p is None or str(p).strip() == "" else str(p)) for n, p in zip(ids, raw_parent, strict=True)}
roots = [n for n in ids if parent_of[n] is None]
root = roots[0] if roots else ids[0]
# a row whose parent is missing from the table hangs directly off the central topic
for n in ids:
    if n != root and parent_of[n] not in labels:
        parent_of[n] = root

order = df[SIBLING_ORDER] if SIBLING_ORDER in df.columns else pd.Series(np.nan, index=df.index)
ranked = np.argsort(pd.to_numeric(order, errors="coerce").to_numpy(dtype=float), kind="stable")
children = {n: [] for n in ids}
for n in (ids[k] for k in ranked):
    if n != root:
        children[parent_of[n]].append(n)

preorder, stack, depth = [], [root], {root: 0}
while stack:
    node = stack.pop()
    preorder.append(node)
    for child in children[node]:
        depth[child] = depth[node] + 1
    stack.extend(reversed(children[node]))

leaf_count = dict.fromkeys(preorder, 0)
for n in reversed(preorder):
    leaf_count[n] = max(leaf_count[n], 1) if not children[n] else leaf_count[n]
    if n != root:
        leaf_count[parent_of[n]] += leaf_count[n]

# split the main branches, in order, where the leaf counts of the two sides are closest
branches = children[root]
weights = np.array([leaf_count[b] for b in branches], dtype=float)
if len(branches) > 1:
    cums = np.cumsum(weights)[:-1]
    split = int(np.argmin(np.abs(weights.sum() - 2 * cums))) + 1
else:
    split = len(branches)
branch_of, side = {}, {}
for i, b in enumerate(branches):
    branch_of[b], side[b] = i, 1 if i < split else -1
for n in preorder:
    if depth[n] > 1:
        branch_of[n], side[n] = branch_of[parent_of[n]], side[parent_of[n]]

# vertical slots: right side top to bottom, left side continues clockwise from the bottom
slot_index, side_totals = {}, {}
for sgn, side_branches in ((1, branches[:split]), (-1, branches[split:][::-1])):
    pos = 0.0
    for b in side_branches:
        for n in preorder:
            if branch_of.get(n) == branch_of[b] and not children[n]:
                slot_index[n] = pos
                pos += 1
        pos += BRANCH_GAP
    side_totals[sgn] = max(pos - BRANCH_GAP - 1, 0)

area_w = WIDTH - MARGIN["l"] - MARGIN["r"]
area_h = HEIGHT - MARGIN["t"] - MARGIN["b"]
spacing = min((area_h - 34) / max(max(side_totals.values(), default=0), 1), 46)
y = {root: 0.0}
for n in reversed(preorder):
    if n == root:
        continue
    if children[n]:
        y[n] = (y[children[n][0]] + y[children[n][-1]]) / 2
    else:
        y[n] = (side_totals[side[n]] / 2 - slot_index[n]) * spacing

center_half = len(labels[root]) * font_at(0) * CHAR_W / 2 * 1.22 + 12
start_x, end_x = {root: 0.0}, {root: 0.0}
for n in preorder[1:]:
    d = depth[n]
    from_x = center_half if d == 1 else end_x[parent_of[n]]
    start_x[n] = from_x + GAPS[min(d, len(GAPS) - 1)]
    end_x[n] = start_x[n] + len(labels[n]) * font_at(d) * CHAR_W + 8

fig = go.Figure()
for i in range(len(branches)):
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]  # past eight branches the hues repeat
    xs, ys = [], []
    for n in preorder:
        if branch_of.get(n) != i:
            continue
        d, sgn, p = depth[n], side[n], parent_of[n]
        x_from = 0.0 if d == 1 else sgn * end_x[p]
        cx, cy = ribbon(x_from, y[p], sgn * start_x[n], y[n], width_at(d - 1), width_at(d))
        sx, sy = ribbon(sgn * start_x[n], y[n], sgn * end_x[n], y[n], width_at(d), width_at(d))
        xs += cx + sx
        ys += cy + sy
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            fill="toself",
            fillcolor=color,
            line={"width": 0, "color": color, "simplify": False},
            hoverinfo="skip",
            showlegend=False,
        )
    )

for d in sorted({depth[n] for n in preorder if n != root}):
    level = [n for n in preorder if depth[n] == d]
    fig.add_trace(
        go.Scatter(
            x=[side[n] * (start_x[n] + end_x[n]) / 2 for n in level],
            y=[y[n] + width_at(d) / 2 for n in level],
            mode="text",
            text=[labels[n] for n in level],
            textposition="top center",
            textfont={"size": font_at(d), "color": INK if d == 1 else INK_SOFT, "weight": 700 if d == 1 else 400},
            hovertext=[f"{labels[branches[branch_of[n]]]} › {labels[n]}" for n in level],
            hoverinfo="text",
            showlegend=False,
        )
    )

# central topic: a dark ellipse in the neutral text color that sits over the branch roots
fig.add_shape(
    type="circle",
    x0=-center_half,
    x1=center_half,
    y0=-font_at(0) * 1.45,
    y1=font_at(0) * 1.45,
    fillcolor=INK,
    line={"width": 0},
    layer="above",
)
fig.add_annotation(
    x=0, y=0, text=f"<b>{labels[root]}</b>", showarrow=False, font={"size": font_at(0), "color": PAGE_BG}
)

# Style: px-like data units, so the label widths above match the drawn text
reach_x = max(end_x.values()) + 6
y_top = max(y.values()) + 22
y_bottom = min(y.values()) - 8
scale = max(1.0, reach_x / (area_w / 2), (y_top - y_bottom) / area_h)
y_mid = (y_top + y_bottom) / 2
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": "mindmap-basic · python · plotly · anyplot.ai", "font": {"size": 16, "color": INK}, "x": 0.5},
    xaxis={"visible": False, "range": [-area_w / 2 * scale, area_w / 2 * scale], "fixedrange": False},
    yaxis={"visible": False, "range": [y_mid - area_h / 2 * scale, y_mid + area_h / 2 * scale]},
    showlegend=False,
    hoverlabel={"font": {"size": 12}},
)

fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
