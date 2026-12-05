"""anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os
import re
import sys as _sys
from xml.etree import ElementTree as etree


# Prevent this file (pygal.py) from shadowing the installed pygal package
_sys.path = [p for p in _sys.path if p not in ("", os.path.dirname(os.path.abspath(__file__)))]
del _sys

import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint palette)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, semantic roles for the decision tree
GAIN_CLR = "#009E73"  # position 1: optimal route and gains
DECISION_CLR = "#4467A3"  # position 3
CHANCE_CLR = "#BD8233"  # position 4
LOSS_CLR = "#AE3030"  # position 5: losses and pruned marks

W, H = 3200, 1800  # canvas: landscape 16:9

NODE_HALF = 75  # half side of the decision square, radius of the chance circle (plot px)
TRI_W, TRI_STROKE = 34, 50  # terminal triangle: inner half-width and outline width
BRANCH_RATIO = 0.28  # share of a branch's length before its vertical elbow
MARGIN_BOTTOM = 40

# Series titles, in legend order; helper series after the eighth carry no title and stay out of the legend
OPTIMAL, FADED, CROSS = "Optimal route", "Pruned branch", "Pruned mark"
DEC, CHC = "Decision node (EMV)", "Chance node (EMV)"
GAIN, LOSS, FLAT = "Terminal: gain", "Terminal: loss", "Terminal: zero"
TITLES = [OPTIMAL, FADED, CROSS, DEC, CHC, GAIN, LOSS, FLAT]

# Stroke per mark class: (width px, linecap, dash pattern). pygal's own .line rule beats the CSS stroke_style,
# so the SVG filter below writes these as inline styles
STROKES = {
    OPTIMAL: (9, "round", None),
    FADED: (5, "butt", "16,12"),
    CROSS: (8, "round", None),
    DEC: (2 * NODE_HALF, "butt", None),
    GAIN: (TRI_STROKE, "round", None),
    LOSS: (TRI_STROKE, "round", None),
    FLAT: (TRI_STROKE, "round", None),
}

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(GAIN_CLR, INK_MUTED, LOSS_CLR, DECISION_CLR, CHANCE_CLR, GAIN_CLR, LOSS_CLR, INK_MUTED),
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    legend_font_size=44,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=36,
    font_family="DejaVu Sans, sans-serif",
)
OPTS = {
    "width": W,
    "height": H,
    "style": style,
    "title": "tree-decision · python · pygal · anyplot.ai",
    "legend_at_bottom": True,
    "legend_at_bottom_columns": 4,
    "legend_box_size": 36,
    "show_x_guides": False,
    "show_y_guides": False,
    "show_x_labels": False,
    "show_y_labels": False,
    "dots_size": 0,
    "stroke": False,
    "margin": 10,
    "spacing": 12,
    "range": (-100, 1100),
    "xrange": (-100, 1100),
}

# Constants
NODE_ID = "node_id"  # role: node_id
NODE_TYPE = "node_type"  # role: node_type
PARENT_ID = "parent_id"  # role: parent_id
BRANCH = "branch_label"  # role: branch_label
PROB = "probability"  # role: probability
PAYOFF = "payoff"  # role: payoff
EMV = "emv"  # role: emv
PRUNED = "pruned"  # role: pruned

# Data
df = pd.DataFrame(
    [
        ("D1", "decision", None, None, None, None, 290, False),
        ("C1", "chance", "D1", "Launch Product", None, None, 290, False),
        ("D2", "decision", "C1", "High demand", 0.6, None, 550, False),
        ("C3", "chance", "D2", "Expand capacity", None, None, 550, False),
        ("T800", "terminal", "C3", "Strong uptake", 0.5, 800, None, False),
        ("T300", "terminal", "C3", "Weak uptake", 0.5, 300, None, False),
        ("TH", "terminal", "D2", "Keep scale", None, 450, None, True),
        ("TL", "terminal", "C1", "Low demand", 0.4, -100, None, False),
        ("C2", "chance", "D1", "Sell License", None, None, 190, True),
        ("T250", "terminal", "C2", "Accepted", 0.7, 250, None, False),
        ("T50", "terminal", "C2", "Rejected", 0.3, 50, None, False),
        ("T0", "terminal", "D1", "Do Nothing", None, 0, None, True),
    ],
    columns=[NODE_ID, NODE_TYPE, PARENT_ID, BRANCH, PROB, PAYOFF, EMV, PRUNED],
)


# Plot
def probe_render(count, bottom):
    """Render count placeholder series: pygal's plot size and data-to-pixel scale."""
    probe = pygal.XY(**OPTS)
    probe.margin_bottom = bottom
    for i in range(count):
        probe.add(TITLES[i] if i < len(TITLES) else None, [(0, 0), (1000, 1000)], stroke=True)
    return probe.render().decode()


def plot_height(svg):
    return float(re.search(r'class="plot"><rect x="0" y="0" width="[\d.]+" height="([\d.]+)"', svg).group(1))


# pygal reserves legend room for every series, drawn ones or not: one series per polyline (branches, trunks,
# cross strokes) and per node. The bottom margin gives back what the untitled helper series reserved.
n_series = (len(df) - 1) + df[PARENT_ID].nunique() + 2 * int(df[PRUNED].sum()) + len(df)
probe_svg = probe_render(len(TITLES), MARGIN_BOTTOM)
row_height = plot_height(probe_svg) - plot_height(probe_render(len(TITLES) + 4, MARGIN_BOTTOM))  # one legend row
margin_bottom = MARGIN_BOTTOM - row_height * (n_series // 4 - len(TITLES) // 4)
PLOT_W, PLOT_H = (
    float(v)
    for v in re.search(r'class="plot"><rect x="0" y="0" width="([\d.]+)" height="([\d.]+)"', probe_svg).groups()
)
# the probe path runs from unit (0, 0) at (px0, py0) to unit (1000, 1000) at (px1, py1)
px0, py0, px1, py1 = (
    float(v) for v in re.search(r'd="M([\d.]+) ([\d.]+) L([\d.]+) ([\d.]+)"', probe_svg.split("serie-0")[1]).groups()
)
SX, SY = (px1 - px0) / 1000, (py0 - py1) / 1000


def ux(px):
    return (px - px0) / SX


def uy(py):
    return (py0 - py) / SY


def fmt_k(v):
    return f"${v:,.0f}K" if v >= 0 else f"−${abs(v):,.0f}K"


def text(x, y, s, size, fill, weight="normal", anchor="middle", italic=False):
    node = etree.Element("text", x=f"{x:.1f}", y=f"{y:.1f}", fill=fill)
    node.set("text-anchor", anchor)
    node.set("font-size", str(size))
    node.set("font-weight", weight)
    if italic:
        node.set("font-style", "italic")
    node.text = s
    return node


# Layout: depth gives x, leaves are spread evenly, a parent sits between its first and last child
tree = df.drop_duplicates(NODE_ID)
kids = {p: g[NODE_ID].tolist() for p, g in tree.dropna(subset=[PARENT_ID]).groupby(PARENT_ID, sort=False)}
root = tree.loc[tree[PARENT_ID].isna(), NODE_ID].iloc[0]
info = tree.set_index(NODE_ID)
depth, order, stack = {root: 0}, [], [root]
while stack:
    node = stack.pop()
    order.append(node)
    for child in reversed(kids.get(node, [])):
        depth[child] = depth[node] + 1
        stack.append(child)
leaves = [n for n in order if n not in kids]
LEFT, RIGHT, TOP, BOTTOM = 160, PLOT_W - 380, 150, PLOT_H - 130
step_x = (RIGHT - LEFT) / max(max(depth.values()), 1)
xpos = {n: LEFT + d * step_x for n, d in depth.items()}
ypos = {n: TOP + i * (BOTTOM - TOP) / max(len(leaves) - 1, 1) for i, n in enumerate(leaves)}
for n in reversed(order):
    if n in kids:
        ypos[n] = (ypos[kids[n][0]] + ypos[kids[n][-1]]) / 2
faded = {}
for n in order:
    faded[n] = bool(info.at[n, PRUNED]) or faded.get(info.at[n, PARENT_ID], False)

# Branch paths (plot px); a pruned branch starts at the nearest sibling elbow, so no dashes lie on a solid trunk
paths = {True: [], False: []}  # faded -> list of polylines
crosses, notes = [], []
trunk_done = set()
for n in order[1:]:
    p = info.at[n, PARENT_ID]
    mx = xpos[p] + BRANCH_RATIO * (xpos[n] - xpos[p])
    if p not in trunk_done:
        paths[faded[p]].append([(xpos[p], ypos[p]), (mx, ypos[p])])
        trunk_done.add(p)
    lo, hi = sorted((ypos[p], ypos[n]))
    between = [ypos[s] for s in kids[p] if s != n and lo < ypos[s] < hi]
    start = ypos[p]
    if between:
        start = max(between) if ypos[n] > ypos[p] else min(between)
    paths[faded[n]].append([(mx, start), (mx, ypos[n]), (xpos[n], ypos[n])])
    if info.at[n, PRUNED]:
        if abs(ypos[n] - start) >= 120:
            crosses.append((mx, (start + ypos[n]) / 2))
        else:
            crosses.append((mx + 0.7 * (xpos[n] - mx), ypos[n]))
    # branch name above the run, probability below it
    ink = INK_MUTED if faded[n] else INK
    notes.append(text(mx + 28, ypos[n] - 20, info.at[n, BRANCH], 40, ink, "normal" if faded[n] else "bold", "start"))
    if pd.notna(info.at[n, PROB]):
        notes.append(text(mx + 28, ypos[n] + 52, f"p = {info.at[n, PROB]:g}", 40, ink, anchor="start", italic=True))

# Marks of each node type (plot px) and the text on them
decision_marks, chance_marks, term = [], [], {GAIN: [], LOSS: [], FLAT: []}
for n in order:
    kind, x, y = info.at[n, NODE_TYPE], xpos[n], ypos[n]
    if n not in kids:  # a leaf is a terminal node
        payoff = info.at[n, PAYOFF]
        key = GAIN if payoff > 0 else (LOSS if payoff < 0 else FLAT)
        term[key].append([(x - TRI_W, y - 40), (x - TRI_W, y + 40), (x + TRI_W, y), (x - TRI_W, y - 40)])
        notes.append(text(x + TRI_W + TRI_STROKE / 2 + 22, y + 15, fmt_k(payoff), 44, INK, "bold", "start"))
        continue
    is_decision = kind == info.at[root, NODE_TYPE]  # the root is a decision node
    if is_decision:
        decision_marks.append([(x - NODE_HALF, y), (x + NODE_HALF, y)])
    else:
        chance_marks.append((x, y))
    label_ink = "#FFFFFF" if is_decision else "#1A1A17"
    notes.append(text(x, y - 8, "EMV", 30, label_ink, "bold"))
    notes.append(text(x, y + 34, fmt_k(info.at[n, EMV]), 38, label_ink, "bold"))
cross_marks = []
for cx, cy in crosses:
    cross_marks += [[(cx - 24, cy - 24), (cx + 24, cy + 24)], [(cx - 24, cy + 24), (cx + 24, cy - 24)]]

# Every polyline is a pygal XY series; the first of each class carries the legend entry
specs = [
    (OPTIMAL, GAIN_CLR, [[(ux(x), uy(y)) for x, y in line] for line in paths[False]]),
    (FADED, INK_MUTED, [[(ux(x), uy(y)) for x, y in line] for line in paths[True]]),
    (CROSS, LOSS_CLR, [[(ux(x), uy(y)) for x, y in line] for line in cross_marks]),
    (DEC, DECISION_CLR, [[(ux(x), uy(y)) for x, y in line] for line in decision_marks]),
    (CHC, CHANCE_CLR, [[(ux(x), uy(y)) for x, y in chance_marks]]),
    (GAIN, GAIN_CLR, [[(ux(x), uy(y)) for x, y in line] for line in term[GAIN]]),
    (LOSS, LOSS_CLR, [[(ux(x), uy(y)) for x, y in line] for line in term[LOSS]]),
    (FLAT, INK_MUTED, [[(ux(x), uy(y)) for x, y in line] for line in term[FLAT]]),
]
series_class = [title for title, _, lines in specs for _ in lines]
style.colors = tuple(color for _, color, lines in specs for _ in lines)


def finish_svg(root_el):
    for g in root_el.iter():
        cls = (g.get("class") or "").split()
        if len(cls) > 1 and cls[1].startswith("serie-"):
            width, cap, dash = STROKES.get(series_class[int(cls[1][6:])], (None, None, None))
            for path in g.iter("path"):
                css = f"stroke-width:{width}px;stroke-linecap:{cap};stroke-linejoin:round;stroke-opacity:1;"
                path.set("style", css + (f"stroke-dasharray:{dash};" if dash else ""))
        if cls[-1:] == ["text-overlay"]:
            g.extend(notes)
    return root_el


chart = pygal.XY(**OPTS)
chart.margin_bottom = margin_bottom
chart.add_xml_filter(finish_svg)
for title, _, lines in specs:
    for i, pts in enumerate(lines):
        if title == CHC:
            chart.add(title if i == 0 else None, pts, dots_size=NODE_HALF)
        else:
            chart.add(title if i == 0 else None, pts, stroke=True)

# Save
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
