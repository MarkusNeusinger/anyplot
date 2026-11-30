"""anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os
import sys as _sys


# Prevent this file (pygal.py) from shadowing the installed pygal package
_sys.path = [p for p in _sys.path if p not in ("", os.path.dirname(os.path.abspath(__file__)))]
del _sys

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint palette)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic assignments for decision tree node roles
DECISION_CLR = "#4467A3"  # blue (Imprint #3)
CHANCE_CLR = "#BD8233"  # ochre (Imprint #4)
GAIN_CLR = "#009E73"  # brand green (Imprint #1, semantic: gain/profit)
LOSS_CLR = "#AE3030"  # matte red (Imprint #5, semantic: loss)
AMBER = "#DDCC77"  # amber anchor — golden border for optimal outcome region

FONT = "DejaVu Sans, sans-serif"
W, H = 3200, 1800  # canvas: landscape 16:9, canonical Imprint size

# Node shape sizes for 3200×1800 canvas
DEC_HALF = 48  # decision square half-side
CHC_R = 40  # chance circle radius
TRI = 50  # terminal triangle half-side (larger for clear visibility)

# SVG overlay font sizes at native 3200×1800 pixels
FS = {"branch": 24, "prob": 23, "payoff": 28, "emv_hdr": 20, "emv_val": 23, "caption": 23}

# Constants
DECISION, CHANCE, TERMINAL = "decision", "chance", "terminal"  # the three node kinds of a decision tree

# Columns: set these to your table's column names
NODE_ID = "Node"  # role: node_id
NODE_TYPE = "Node type"  # role: node_type
PARENT_ID = "Parent"  # role: parent_id
BRANCH_LABEL = "Branch"  # role: branch_label
PROBABILITY = "Probability"  # role: probability
PAYOFF = "Payoff (thousand USD)"  # role: payoff
NODE_NAME = "Node name"  # role: extra

# Data: New Product Launch decision tree, one row per node (replace with your own table)
df = pd.DataFrame(
    {
        NODE_ID: ["D1", "C1", "C2", "T1", "T2", "T3", "T4", "T5"],
        NODE_TYPE: [DECISION, CHANCE, CHANCE, TERMINAL, TERMINAL, TERMINAL, TERMINAL, TERMINAL],
        PARENT_ID: [None, "D1", "D1", "C1", "C1", "C2", "C2", "D1"],
        BRANCH_LABEL: [
            None,
            "Launch Product",
            "Sell License",
            "High Demand",
            "Low Demand",
            "Accepted",
            "Rejected",
            "Do Nothing",
        ],
        PROBABILITY: [None, None, None, 0.6, 0.4, 0.7, 0.3, None],
        PAYOFF: [None, None, None, 500, -100, 250, 50, 0],
        NODE_NAME: ["Strategy\nChoice", "Market\nOutcome", "License\nResult", None, None, None, None, None],
    }
)

# Plot: everything below is derived from df
n_rows = len(df)
pos_of = {nid: i for i, nid in enumerate(df[NODE_ID])}
parent = [pos_of.get(p) for p in df[PARENT_ID]]  # row position of each parent, None for a root
kids = {i: [j for j in range(n_rows) if parent[j] == i] for i in range(n_rows)}
roots = [i for i in range(n_rows) if parent[i] is None]
prob = pd.to_numeric(df[PROBABILITY], errors="coerce").to_numpy(dtype=float)
payoff = pd.to_numeric(df[PAYOFF], errors="coerce").to_numpy(dtype=float)

# Node kind from the tree itself: no children = terminal, probabilities on the branches = chance, else decision
kind = {
    i: TERMINAL if not kids[i] else (CHANCE if any(prob[j] == prob[j] for j in kids[i]) else DECISION)
    for i in range(n_rows)
}
depth = {}
for i in range(n_rows):
    d, cur = 0, i
    while parent[cur] is not None:
        cur = parent[cur]
        d += 1
    depth[i] = d
max_depth = max(depth.values())

# EMV rollback: chance = probability-weighted sum, decision = best child, terminal = payoff
emv = {}
best = {}


def rollback(i):
    for k in kids[i]:
        rollback(k)
    if not kids[i]:
        emv[i] = payoff[i]
    elif kind[i] == DECISION:
        best[i] = max(kids[i], key=lambda k: emv[k])
        emv[i] = emv[best[i]]
    else:
        emv[i] = sum(prob[k] * emv[k] for k in kids[i])


for r in roots:
    rollback(r)

# Optimal path: the best child at every decision, and all children of chance nodes below it
optimal = set(roots)
for i in range(n_rows):
    if parent[i] in optimal and (kind[parent[i]] != DECISION or best[parent[i]] == i):
        optimal.add(i)

# Layout: leaves take slots top to bottom (a larger gap between sibling groups), parents sit at their children's mean
slot, prev_par, slot_y = 0.0, None, {}
for i in (i for i in range(n_rows) if kind[i] == TERMINAL):
    if prev_par is not None:
        slot += 380 if parent[i] == prev_par else 900
    slot_y[i] = slot
    prev_par = parent[i]
top_y, bottom_y = 240, 1700
scale = (bottom_y - top_y) / (max(slot_y.values()) or 1)
nodes = {}


def place(nid):
    if nid in slot_y:
        y = top_y + slot_y[nid] * scale
    else:
        placed = {k: place(k)["y"] for k in kids[nid]}
        # centre on the sub-branches; a terminal hanging straight off this node is left out
        inner = [v for k, v in placed.items() if k not in slot_y] or list(placed.values())
        y = (min(inner) + max(inner)) / 2
    nodes[nid] = {"y": y}
    return nodes[nid]


for r in roots:
    place(r)
x_left, x_right = 400, 2567
for nid in range(n_rows):
    d = depth[nid]
    # a terminal reached straight from the root sits one column in, like a chance node
    col = 1 if (kind[nid] == TERMINAL and d == 1) else d
    if kind[nid] == TERMINAL and d > 1:
        col = max_depth
    name = df[NODE_NAME].iloc[nid]
    nodes[nid].update(
        {
            "type": kind[nid],
            "x": x_left + (x_right - x_left) * (0 if col == 0 else (1100 / 2167 if col == 1 else 1)),
            "emv": emv[nid],
            "payoff": payoff[nid],
            "label": name if isinstance(name, str) else "",
        }
    )

branches = [
    (parent[n], n, df[BRANCH_LABEL].iloc[n], None if prob[n] != prob[n] else float(prob[n]), n not in optimal)
    for n in range(n_rows)
    if parent[n] is not None
]
opt_top = best.get(roots[0])

# Imprint palette passed to pygal Style (first series = brand green)
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(DECISION_CLR, CHANCE_CLR, GAIN_CLR, LOSS_CLR, INK_MUTED),
    title_font_size=66,
    legend_font_size=44,
    label_font_size=56,
    major_label_font_size=56,
    value_font_size=36,
    font_family=FONT,
)


def fmt_k(v):
    return f"${v:,.0f}K" if v >= 0 else f"−${abs(v):,.0f}K"


def elbow(x1, y1, x2, y2, ratio=0.55):
    mx = x1 + (x2 - x1) * ratio
    return f"M {x1},{y1} L {mx},{y1} L {mx},{y2} L {x2},{y2}", mx


def tx(x, y, s, size, fill=None, weight="normal", anchor="middle", italic=False):
    fill = fill or INK
    fs = ' font-style="italic"' if italic else ""
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
        f'fill="{fill}" font-weight="{weight}" font-family="{FONT}"{fs}>{s}</text>'
    )


# Build pygal XY chart — provides native legend, tooltips, and themed background
chart = pygal.XY(
    width=W,
    height=H,
    style=style,
    title="tree-decision · python · pygal · anyplot.ai",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=5,
    legend_box_size=26,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    dots_size=0,
    stroke=False,
    range=(0, H),
    xrange=(0, W),
    margin=10,
    margin_bottom=5,
    spacing=8,
    tooltip_border_radius=8,
    tooltip_fancy_mode=True,
    value_formatter=fmt_k,
)

chart.add(
    "Decision Node",
    [
        {
            "value": (n["x"], n["y"]),
            "label": n["label"].replace("\n", " "),
            "xlink": {"title": f"EMV: ${n['emv']:.0f}K | Optimal: {df[BRANCH_LABEL].iloc[opt_top]}"},
        }
        for n in nodes.values()
        if n["type"] == DECISION
    ],
)
chart.add(
    "Chance Node",
    [
        {
            "value": (n["x"], n["y"]),
            "label": n["label"].replace("\n", " "),
            "xlink": {"title": f"EMV: ${n['emv']:.0f}K"},
        }
        for n in nodes.values()
        if n["type"] == CHANCE
    ],
)
chart.add(
    "Terminal (Gain)",
    [
        {"value": (n["x"], n["y"]), "label": fmt_k(n["payoff"])}
        for n in nodes.values()
        if n["type"] == TERMINAL and n["payoff"] > 0
    ],
)
chart.add(
    "Terminal (Loss)",
    [
        {"value": (n["x"], n["y"]), "label": fmt_k(n["payoff"])}
        for n in nodes.values()
        if n["type"] == TERMINAL and n["payoff"] < 0
    ],
)
chart.add(
    "Terminal (Neutral)",
    [
        {"value": (n["x"], n["y"]), "label": fmt_k(n["payoff"])}
        for n in nodes.values()
        if n["type"] == TERMINAL and n["payoff"] == 0
    ],
)

base_svg = chart.render().decode("utf-8")

# SVG defs: node gradients + drop-shadow filter
defs = "".join(
    [
        "<defs>",
        '<filter id="sh" x="-20%" y="-20%" width="150%" height="150%">',
        '<feGaussianBlur in="SourceAlpha" stdDeviation="4" result="b"/>',
        '<feOffset dx="2" dy="3" result="s"/>',
        '<feFlood flood-color="#000" flood-opacity="0.18" result="c"/>',
        '<feComposite in="c" in2="s" operator="in" result="shadow"/>',
        '<feMerge><feMergeNode in="shadow"/><feMergeNode in="SourceGraphic"/></feMerge>',
        "</filter>",
        '<linearGradient id="g_d" x1="0%" y1="0%" x2="100%" y2="100%">',
        f'<stop offset="0%" stop-color="#6688C8"/><stop offset="100%" stop-color="{DECISION_CLR}"/>',
        "</linearGradient>",
        '<linearGradient id="g_c" x1="0%" y1="0%" x2="100%" y2="100%">',
        f'<stop offset="0%" stop-color="#D8A060"/><stop offset="100%" stop-color="{CHANCE_CLR}"/>',
        "</linearGradient>",
        "</defs>",
    ]
)

g = ['<g id="dt">']

# Amber golden border highlights the optimal outcome region: the subtree under the best choice
opt_nodes = [nodes[n] for n in optimal if n not in roots]
if opt_top is not None and opt_nodes:
    box_x0 = nodes[opt_top]["x"] - 60
    box_x1 = max(n["x"] for n in opt_nodes) + 233
    box_y0 = min(n["y"] for n in opt_nodes) - 85
    box_y1 = max(n["y"] for n in opt_nodes) + 65
    g.append(
        f'<rect x="{box_x0}" y="{box_y0}" width="{box_x1 - box_x0}" height="{box_y1 - box_y0}" '
        f'fill="{AMBER}" fill-opacity="0.05" stroke="{AMBER}" stroke-width="3" rx="14" opacity="0.7"/>'
    )
    g.append(tx(box_x1 - 15, box_y0 + 27, "Optimal", 22, fill=AMBER, weight="bold", anchor="end"))

# Branch connectors
for src, dst, label, branch_prob, pruned in branches:
    p, c = nodes[src], nodes[dst]
    path_d, mx = elbow(p["x"], p["y"], c["x"], c["y"])
    if pruned:
        g.append(
            f'<path d="{path_d}" fill="none" stroke="{INK_MUTED}" '
            f'stroke-width="2" opacity="0.45" stroke-dasharray="14,8"/>'
        )
    else:
        g.append(f'<path d="{path_d}" fill="none" stroke="{GAIN_CLR}" stroke-width="4" opacity="0.9"/>')

    vy = p["y"] + (c["y"] - p["y"]) * 0.45
    lc, fw = (INK_MUTED, "normal") if pruned else (INK, "bold")
    g.append(tx(mx - 16, vy, label, FS["branch"], fill=lc, weight=fw, anchor="end"))

    if branch_prob is not None:
        pc = INK_MUTED if pruned else CHANCE_CLR
        g.append(tx(mx + 16, vy, f"p = {branch_prob:g}", FS["prob"], fill=pc, anchor="start", italic=True))

    if pruned:
        # X mark near top of vertical segment — avoids crowding with branch labels
        sy = p["y"] + (c["y"] - p["y"]) * 0.10
        g.append(
            f'<line x1="{mx - 10}" y1="{sy - 9}" x2="{mx + 10}" y2="{sy + 9}" '
            f'stroke="{LOSS_CLR}" stroke-width="3" opacity="0.7"/>'
        )
        g.append(
            f'<line x1="{mx - 10}" y1="{sy + 9}" x2="{mx + 10}" y2="{sy - 9}" '
            f'stroke="{LOSS_CLR}" stroke-width="3" opacity="0.7"/>'
        )

# Nodes
for nd in nodes.values():
    x, y, ntype = nd["x"], nd["y"], nd["type"]
    if ntype == DECISION:
        g.append(
            f'<rect x="{x - DEC_HALF}" y="{y - DEC_HALF}" width="{DEC_HALF * 2}" '
            f'height="{DEC_HALF * 2}" fill="url(#g_d)" stroke="{PAGE_BG}" '
            f'stroke-width="3" rx="8" filter="url(#sh)"/>'
        )
        g.append(tx(x, y - 6, "EMV", FS["emv_hdr"], fill="white", weight="bold"))
        g.append(tx(x, y + 18, f"${nd['emv']:.0f}K", FS["emv_val"], fill="white", weight="bold"))
        for i, line in enumerate(nd["label"].split("\n")):
            g.append(tx(x, y + DEC_HALF + 30 + i * 28, line, FS["caption"], fill=DECISION_CLR, weight="bold"))
    elif ntype == CHANCE:
        g.append(
            f'<circle cx="{x}" cy="{y}" r="{CHC_R}" fill="url(#g_c)" '
            f'stroke="{PAGE_BG}" stroke-width="3" filter="url(#sh)"/>'
        )
        g.append(tx(x, y - 5, "EMV", FS["emv_hdr"] - 2, fill="white", weight="bold"))
        g.append(tx(x, y + 16, f"${nd['emv']:.0f}K", FS["emv_val"] - 2, fill="white", weight="bold"))
        for i, line in enumerate(nd["label"].split("\n")):
            g.append(tx(x, y + CHC_R + 28 + i * 26, line, FS["caption"], fill=CHANCE_CLR, weight="bold"))
    elif ntype == TERMINAL:
        payoff = nd["payoff"]
        fill = GAIN_CLR if payoff > 0 else (LOSS_CLR if payoff < 0 else INK_MUTED)
        pts_str = f"{x - TRI},{y - TRI} {x - TRI},{y + TRI} {x + TRI},{y}"
        g.append(f'<polygon points="{pts_str}" fill="{fill}" stroke="{PAGE_BG}" stroke-width="2" filter="url(#sh)"/>')
        g.append(tx(x + TRI + 18, y + 9, fmt_k(payoff), FS["payoff"], fill=fill, weight="bold", anchor="start"))

g.append("</g>")

svg_out = base_svg.replace("</svg>", f"{defs}\n{chr(10).join(g)}\n</svg>")

with open(f"plot-{THEME}.svg", "w") as f:
    f.write(svg_out)

cairosvg.svg2png(bytestring=svg_out.encode("utf-8"), write_to=f"plot-{THEME}.png")

html_content = (
    "<!DOCTYPE html>\n<html>\n<head>\n"
    f"    <title>tree-decision &middot; python &middot; pygal &middot; anyplot.ai</title>\n"
    f"    <style>\n"
    f"        body {{ margin: 0; padding: 20px; background: {PAGE_BG}; font-family: sans-serif; }}\n"
    f"        .container {{ max-width: 100%; margin: 0 auto; text-align: center; }}\n"
    f"        object {{ width: 100%; max-width: {W}px; height: auto; }}\n"
    f"    </style>\n</head>\n<body>\n"
    '    <div class="container">\n'
    f'        <object type="image/svg+xml" data="plot-{THEME}.svg">Decision tree</object>\n'
    "    </div>\n</body>\n</html>"
)
with open(f"plot-{THEME}.html", "w") as f:
    f.write(html_content)
