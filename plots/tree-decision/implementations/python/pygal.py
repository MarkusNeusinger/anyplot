"""anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os
import re
import sys as _sys


# Prevent this file (pygal.py) from shadowing the installed pygal package
_sys.path = [p for p in _sys.path if p not in ("", os.path.dirname(os.path.abspath(__file__)))]
del _sys

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning anchor outside the categorical pool: frames the optimal route

# Semantic roles drawn from the Imprint palette
OPTIMAL_CLR = IMPRINT_PALETTE[0]  # brand green: the optimal route and gains
DECISION_CLR = IMPRINT_PALETTE[2]  # blue: decision nodes
CHANCE_CLR = IMPRINT_PALETTE[3]  # ochre: chance nodes
LOSS_CLR = IMPRINT_PALETTE[4]  # matte red: losses and pruned-branch marks

FONT = "DejaVu Sans, sans-serif"
W, H = 3200, 1800  # canvas: landscape 16:9

# Constants: layout of the picture, true for any tree
X_ROOT, X_LEAF = 400, 2567  # canvas x of the root and of the deepest leaves
Y_TOP, Y_BOT = 255, 1620  # canvas y of the first and the last leaf
Y_EDGE_TOP, Y_EDGE_BOT = 150, 150  # data range kept above the first and below the last leaf
CHANCE = "chance"  # the node type drawn as a circle, whose branches carry probabilities
ELBOW = 0.55  # where a branch turns, as a share of the way to its child
DEC_HALF, CHC_R, TRI = 70, 64, 56  # decision square half-side, chance radius, terminal triangle half-side
FS_LABEL, FS_NODE, FS_EMV, FS_LEGEND = 40, 38, 32, 42  # text sizes in canvas pixels

# Columns: set these to your table's column names
NODE_ID = "node_id"  # role: node_id
NODE_TYPE = "node_type"  # role: node_type
PARENT_ID = "parent_id"  # role: parent_id
BRANCH = "branch_label"  # role: branch_label
PROBABILITY = "probability"  # role: probability
PAYOFF = "payoff"  # role: payoff

# Data: replace this block with your own table, listing every parent before its children
# Example: launch a product (EMV 0.6 x 500 + 0.4 x -100 = 260), sell a license (0.7 x 250 + 0.3 x 50 = 190) or do nothing (0)
df = pd.DataFrame(
    [
        ("Strategy Choice", "decision", None, None, None, None),
        ("Market Outcome", "chance", "Strategy Choice", "Launch Product", None, None),
        ("Launch, high demand", "terminal", "Market Outcome", "High Demand", 0.6, 500),
        ("Launch, low demand", "terminal", "Market Outcome", "Low Demand", 0.4, -100),
        ("License Result", "chance", "Strategy Choice", "Sell License", None, None),
        ("License accepted", "terminal", "License Result", "Accepted", 0.7, 250),
        ("License rejected", "terminal", "License Result", "Rejected", 0.3, 50),
        ("Do nothing", "terminal", "Strategy Choice", "Do Nothing", None, 0),
    ],
    columns=[NODE_ID, NODE_TYPE, PARENT_ID, BRANCH, PROBABILITY, PAYOFF],
)

# Plot: reads only df and the constants above
kind = df.set_index(NODE_ID)[NODE_TYPE].to_dict()
parent = df.set_index(NODE_ID)[PARENT_ID].to_dict()
label = df.set_index(NODE_ID)[BRANCH].to_dict()
prob = df.set_index(NODE_ID)[PROBABILITY].to_dict()
ids = df[NODE_ID].tolist()
kids = {n: [] for n in ids}
for n in ids:
    if parent[n] in kids:
        kids[parent[n]].append(n)

# A node whose parent is not in the table is a root
depth = {}
for n in ids:
    depth[n] = depth[parent[n]] + 1 if parent[n] in kids else 0
xs = {n: X_ROOT + depth[n] * (X_LEAF - X_ROOT) / max(max(depth.values()), 1) for n in ids}

# Leaves in table order spread evenly down the canvas; a parent sits midway between its outer children
leaves = [n for n in ids if not kids[n]]
ys = dict(zip(leaves, np.linspace(Y_TOP, Y_BOT, len(leaves)), strict=True))

# Rollback: a chance node averages its children by probability, a decision node takes the best one
emv, best = df.set_index(NODE_ID)[PAYOFF].to_dict(), {}
for n in reversed(ids):
    if kids[n]:
        ys[n] = (ys[kids[n][0]] + ys[kids[n][-1]]) / 2
        if kind[n] == CHANCE:
            emv[n] = sum(prob[c] * emv[c] for c in kids[n])
        else:
            best[n] = max(kids[n], key=lambda c: emv[c])
            emv[n] = emv[best[n]]

# A branch is pruned when its parent decision prefers a sibling, or when its own parent is pruned
pruned = {}
for n in ids:
    p = parent[n]
    pruned[n] = False if p not in kids else pruned[p] or (kind[p] != CHANCE and best[p] != n)
branches = [n for n in ids if parent[n] in kids]


def money(v):
    return f"${v:,.0f}K" if v >= 0 else f"−${abs(v):,.0f}K"


def elbow(n):
    """The four corners of the branch that leads into node n, in layout coordinates."""
    p = parent[n]
    mx = xs[p] + (xs[n] - xs[p]) * ELBOW
    return [(xs[p], ys[p]), (mx, ys[p]), (mx, ys[n]), (xs[n], ys[n])]


def cross(x, y, r=15):
    """The two strokes of a cross mark centred on (x, y), one list of points each."""
    return [[(x - r, y - r), (x + r, y + r)], [(x - r, y + r), (x + r, y - r)]]


# One pygal series per stroke: the optimal route solid, pruned branches dashed, a cross mark on each pruned branch
solid, dashed = {"linecap": "round", "linejoin": "round"}, {"dasharray": "16,10"}
mark = {"linecap": "round"}
strokes = []  # (series name, layout points, color, stroke style)
for n in branches:
    pts = elbow(n)
    strokes.append((f"Branch {label[n]}", pts, INK_MUTED if pruned[n] else OPTIMAL_CLR, dashed if pruned[n] else solid))
    if pruned[n] and not pruned[parent[n]]:
        (mx, _), (x2, y2) = pts[2], pts[3]
        for k, line in enumerate(cross((mx + x2) / 2, y2)):
            strokes.append((f"Pruned mark {label[n]} {k}", line, LOSS_CLR, mark))

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(clr for _, _, clr, _ in strokes) + (CHANCE_CLR,),
    stroke_width=5,
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    font_family=FONT,
)

chart = pygal.XY(
    width=W,
    height=H,
    style=style,
    title="tree-decision · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_axis=False,
    show_y_axis=False,
    range=(-(Y_BOT + Y_EDGE_BOT), -(Y_TOP - Y_EDGE_TOP)),
    xrange=(0, W),
    margin=0,
    margin_top=10,
    margin_bottom=10,
    value_formatter=money,
)
for series_name, pts, _, stroke_style in strokes:
    chart.add(series_name, [(x, -y) for x, y in pts], stroke=True, show_dots=False, stroke_style=stroke_style)
chart.add("Chance node", [(xs[n], -ys[n]) for n in ids if kind[n] == CHANCE], stroke=False, dots_size=CHC_R)

base_svg = chart.render().decode("utf-8")

# Overlay positions: fit the layout-to-canvas mapping from the branch paths pygal drew (one path point per layout point)
drawn = np.array(
    [float(v) for d in re.findall(r'<path d="([^"]*)" class="line', base_svg) for v in re.findall(r"[\d.]+", d)]
    or [0, 0, 1, 1]
)
laid = np.array([pt for _, pts, _, _ in strokes for pt in pts] or [(0, 0), (1, 1)])
(fit_x, shift_x), (fit_y, shift_y) = (np.polyfit(laid[:, k], drawn[k::2], 1) for k in (0, 1))
plot_dx, plot_dy = map(float, re.search(r'translate\(([\d.]+), ([\d.]+)\)" class="plot"', base_svg).groups())


def px(x, y):
    """Canvas pixel of a layout point."""
    return plot_dx + fit_x * x + shift_x, plot_dy + fit_y * y + shift_y


def tx(x, y, s, size, fill=INK, weight="normal", anchor="middle", italic=False):
    style_attr = ' font-style="italic"' if italic else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" font-family="{FONT}"{style_attr}>{s}</text>'
    )


overlay = []

# Frame around the optimal route (below the nodes so it never covers them)
opt = [n for n in branches if not pruned[n]] or ids
fx0, fy0 = px(min(xs[n] for n in opt) - CHC_R - 45, min(ys[n] for n in opt) - TRI - 55)
fx1, fy1 = px(max(xs[n] for n in opt) + 330, max(ys[n] for n in opt) + TRI + 55)
overlay.append(
    f'<rect x="{fx0:.1f}" y="{fy0:.1f}" width="{fx1 - fx0:.1f}" height="{fy1 - fy0:.1f}" fill="{ANYPLOT_AMBER}" '
    f'fill-opacity="0.07" stroke="{ANYPLOT_AMBER}" stroke-width="4" rx="16"/>'
)
overlay.append(tx(fx1 - 24, fy0 + 48, "Optimal", FS_LABEL, fill=ANYPLOT_AMBER, weight="bold", anchor="end"))

# Branch labels: option name on a decision's branches, probability on a chance node's branches
for n in branches:
    (_, y1), (mx, _), (_, y2), _ = elbow(n)
    cx, cy = px(mx, y1 + (y2 - y1) * 0.45)
    muted = pruned[n]
    overlay.append(
        tx(cx - 20, cy + 14, label[n], FS_LABEL, INK_MUTED if muted else INK, "normal" if muted else "bold", "end")
    )
    if kind[parent[n]] == CHANCE:
        overlay.append(
            tx(
                cx + 20,
                cy + 14,
                f"p = {prob[n]:g}",
                FS_LABEL,
                INK_MUTED if muted else CHANCE_CLR,
                anchor="start",
                italic=True,
            )
        )

# Nodes: squares for decisions, triangles for terminals; chance circles are pygal's own dots
for n in ids:
    cx, cy = px(xs[n], ys[n])
    if kids[n] and kind[n] != CHANCE:
        overlay.append(
            f'<rect x="{cx - DEC_HALF:.1f}" y="{cy - DEC_HALF:.1f}" width="{2 * DEC_HALF}" height="{2 * DEC_HALF}" '
            f'fill="{DECISION_CLR}" stroke="{PAGE_BG}" stroke-width="4" rx="8"/>'
        )
        node_clr = DECISION_CLR
    elif kids[n]:
        node_clr = CHANCE_CLR
    else:
        node_clr = OPTIMAL_CLR if emv[n] > 0 else (LOSS_CLR if emv[n] < 0 else INK_MUTED)
        overlay.append(
            f'<polygon points="{cx - TRI:.1f},{cy - TRI:.1f} {cx - TRI:.1f},{cy + TRI:.1f} {cx + TRI:.1f},{cy:.1f}" '
            f'fill="{node_clr}" stroke="{PAGE_BG}" stroke-width="3"/>'
        )
        overlay.append(tx(cx + TRI + 20, cy + 14, money(emv[n]), FS_LABEL, node_clr, "bold", "start"))
        continue
    overlay.append(tx(cx, cy - 6, "EMV", FS_EMV - 8, "#FFFFFF", "bold"))
    overlay.append(tx(cx, cy + 28, money(emv[n]), FS_EMV, "#FFFFFF", "bold"))
    reach = CHC_R if kind[n] == CHANCE else DEC_HALF
    for i, word in enumerate(n.split()):
        overlay.append(tx(cx, cy + reach + 44 + i * 42, word, FS_NODE, node_clr, "bold"))


# Legend: glyphs match the marks they explain, in full-opacity fills
def SQUARE(x, y, c):
    return f'<rect x="{x}" y="{y - 20}" width="40" height="40" rx="5" fill="{c}"/>'


def CIRCLE(x, y, c):
    return f'<circle cx="{x + 20}" cy="{y}" r="21" fill="{c}"/>'


def TRIANGLE(x, y, c):
    return f'<polygon points="{x},{y - 22} {x},{y + 22} {x + 44},{y}" fill="{c}"/>'


def SOLID(x, y, c):
    return f'<line x1="{x}" y1="{y}" x2="{x + 52}" y2="{y}" stroke="{c}" stroke-width="5"/>'


def DASHED(x, y, c):
    return (
        f'<line x1="{x}" y1="{y}" x2="{x + 52}" y2="{y}" stroke="{c}" stroke-width="3" stroke-dasharray="10,7"/>'
        f'<path d="M {x + 18},{y - 12} l 16,24 m 0,-24 l -16,24" stroke="{LOSS_CLR}" stroke-width="5" '
        'stroke-linecap="round" fill="none"/>'
    )


entries = [
    (SQUARE, DECISION_CLR, "Decision node"),
    (CIRCLE, CHANCE_CLR, "Chance node"),
    (TRIANGLE, OPTIMAL_CLR, "Gain"),
    (TRIANGLE, LOSS_CLR, "Loss"),
    (TRIANGLE, INK_MUTED, "Neutral"),
    (SOLID, OPTIMAL_CLR, "Optimal path"),
    (DASHED, INK_MUTED, "Pruned branch"),
]
widths = [90 + len(text) * FS_LEGEND * 0.6 for _, _, text in entries]
gap = 60
lx = (W - (sum(widths) + gap * (len(entries) - 1))) / 2
ly = H - 62
for (glyph, clr, text), width in zip(entries, widths, strict=True):
    overlay.append(glyph(round(lx, 1), ly, clr))
    overlay.append(tx(lx + 66, ly + 14, text, FS_LEGEND, INK, anchor="start"))
    lx += width + gap

svg_out = base_svg.replace("</svg>", f"{chr(10).join(overlay)}\n</svg>")

# Save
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
