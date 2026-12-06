""" anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: pygal 3.1.3 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-06
"""

import os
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
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: decision nodes blue, chance nodes ochre; gains and the optimal
# route brand green, losses matte red (semantic), a zero payoff muted
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
GAIN = IMPRINT_PALETTE[0]
DECISION_FILL = IMPRINT_PALETTE[2]
CHANCE_FILL = IMPRINT_PALETTE[3]
LOSS = IMPRINT_PALETTE[4]
LIGHT_ON_FILL = "#FAF8F1"  # node text on the blue decision fill
DARK_ON_FILL = "#1A1A17"  # node text on the ochre chance fill
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"

# Constants
DECISION, CHANCE, TERMINAL = "decision", "chance", "terminal"  # the node types the spec names
W, H = 3200, 1800  # landscape canvas
TITLE_FS, MARGIN, SPACING = 66, 10, 10  # pygal's title size, outer margin and title spacing
LEFT, RIGHT = 70, 70  # canvas margins beside the tree
TOP, BOTTOM = 200, 1640  # the tree's band between the subtitle and the key row
ROW_REF = 130  # leaf spacing at which every size below is used as is; denser trees scale down
NODE_FS, LABEL_FS, PROB_FS, PAYOFF_FS, KEY_FS = 44, 44, 42, 46, 44
TRI = 44  # half height of a terminal triangle
TRUNK_GAP = 50  # from a node's edge to the vertical trunk of its branches
LEAD = 66  # from the trunk to a branch label, leaving room for the pruned cross

# Columns: set these to your table's column names
NODE = "Node"  # role: node_id
NODE_TYPE = "Node type"  # role: node_type
PARENT = "Parent node"  # role: parent_id
BRANCH = "Branch"  # role: branch_label
PROBABILITY = "Probability"  # role: probability
PAYOFF = "Payoff (thousand USD)"  # role: payoff

# Data: replace this block with your own table, for example df = pd.read_csv("decision_tree.csv")
# A two-stage product decision: launch, license or do nothing; after a launch the
# demand is known and a second decision follows (expand or keep capacity on high
# demand, cut the price or withdraw on low demand)
df = pd.DataFrame(
    [
        ("Launch decision", "decision", None, None, None, None),
        ("Market demand", "chance", "Launch decision", "Launch product", None, None),
        ("Capacity plan", "decision", "Market demand", "High demand", 0.6, None),
        ("Growth", "chance", "Capacity plan", "Expand plant", None, None),
        ("Expand, strong growth", "terminal", "Growth", "Strong growth", 0.7, 900),
        ("Expand, growth stalls", "terminal", "Growth", "Growth stalls", 0.3, 150),
        ("Keep capacity", "terminal", "Capacity plan", "Keep capacity", None, 500),
        ("Pricing response", "decision", "Market demand", "Low demand", 0.4, None),
        ("Cut price", "terminal", "Pricing response", "Cut price", None, -50),
        ("Withdraw", "terminal", "Pricing response", "Withdraw product", None, -150),
        ("Licensee bid", "chance", "Launch decision", "Sell license", None, None),
        ("License accepted", "terminal", "Licensee bid", "Bid accepted", 0.7, 250),
        ("License rejected", "terminal", "Licensee bid", "Bid rejected", 0.3, 50),
        ("Do nothing", "terminal", "Launch decision", "Do nothing", None, 0),
    ],
    columns=[NODE, NODE_TYPE, PARENT, BRANCH, PROBABILITY, PAYOFF],
)

# Plot: reads only df and the constants above
# Tree structure by row: a parent that is missing or names no node makes a root
row_of = {}
for i, node in enumerate(df[NODE]):
    if pd.notna(node) and node not in row_of:
        row_of[node] = i
parent_row = [row_of.get(p) if pd.notna(p) else None for p in df[PARENT]]
children = {i: [] for i in range(len(df))}
for i, parent in enumerate(parent_row):
    if parent is not None and parent != i:
        children[parent].append(i)

# Depth-first order from the roots, children in the table's order; rows that a
# cycle cuts off from every root start a tree of their own
depth, kids, order = {}, {}, []
roots = [i for i, parent in enumerate(parent_row) if parent is None]
for start in roots + list(range(len(df))):
    if start in depth:
        continue
    depth[start] = 0
    stack = [start]
    while stack:
        node = stack.pop()
        order.append(node)
        kids[node] = [c for c in children[node] if c not in depth]
        for child in kids[node]:
            depth[child] = depth[node] + 1
        stack.extend(reversed(kids[node]))
tree_parent = {child: node for node in order for child in kids[node]}

# Node kind: the node_type when it names one the spec knows, else the structure
# (a leaf is terminal, a node whose branches carry probabilities is a chance node)
prob = df[PROBABILITY].to_numpy(dtype=float, na_value=np.nan)
payoff = df[PAYOFF].to_numpy(dtype=float, na_value=np.nan)
types = [str(t).strip().lower() if pd.notna(t) else "" for t in df[NODE_TYPE]]
kind = {}
for node in order:
    if types[node] in (DECISION, CHANCE, TERMINAL):
        kind[node] = types[node]
    elif not kids[node]:
        kind[node] = TERMINAL
    elif any(np.isfinite(prob[c]) for c in kids[node]):
        kind[node] = CHANCE
    else:
        kind[node] = DECISION

# Rollback: a leaf is worth its payoff, a chance node the probability-weighted sum,
# a decision node its best option; the options a decision rejects are pruned, and so
# is everything below them
emv, best = {}, {}
for node in reversed(order):
    options = kids[node]
    if not options:
        emv[node] = payoff[node]
    elif kind[node] == CHANCE:
        emv[node] = sum(prob[c] * emv[c] for c in options)
    else:
        valued = [c for c in options if np.isfinite(emv[c])]
        best[node] = max(valued, key=lambda c: emv[c]) if valued else None
        emv[node] = emv[best[node]] if valued else np.nan
on_path = {}
for node in order:
    parent = tree_parent.get(node)
    chosen = best.get(parent)
    on_path[node] = parent is None or (on_path[parent] and (chosen is None or chosen == node))


def fmt(value):
    if not np.isfinite(value):
        return "–"
    digits = f"{abs(value):,.0f}" if abs(value) >= 100 else f"{abs(value):,.3g}"
    return f"−{digits}" if value < 0 else digits


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text_width(text, size, bold=False):
    return (0.7 if bold else 0.56) * size * len(text)  # DejaVu Sans advance per character


# Layout: depth gives the column, the leaves take one row each in depth-first order,
# a parent sits at the mean row of its children; every size follows the leaf spacing
leaves = [node for node in order if not kids[node]]
row = {leaf: k for k, leaf in enumerate(leaves)}
for node in reversed(order):
    if kids[node]:
        row[node] = np.mean([row[c] for c in kids[node]])
row_h = (BOTTOM - TOP) / max(len(leaves), 1)
scale = min(1.0, row_h / ROW_REF)
labels = {node: fmt(emv[node]) for node in order}
longest = max((len(labels[n]) for n in order if kids[n]), default=3)
node_fs = NODE_FS * scale
node_w = min(max(110 * scale, text_width("0" * longest, node_fs, bold=True) + 40 * scale), 0.85 * row_h)
node_fs = min(node_fs, (node_w - 30 * scale) / (0.7 * longest))
tri = TRI * scale
payoff_fs = PAYOFF_FS * scale
payoff_w = max((text_width(labels[n], payoff_fs, bold=True) for n in leaves), default=0)
half_of = {DECISION: node_w / 2, CHANCE: 0.56 * node_w, TERMINAL: tri}
half = {node: half_of[kind[node]] for node in order}
x_root = LEFT + half_of[CHANCE]
x_term = W - RIGHT - payoff_w - 20 * scale - tri

# Column widths: each column first gets what the longest label of a branch ending in
# it needs (a leaf's branch counts in the last column when its parent is the deepest),
# then the rest of the width is shared evenly
max_depth = max(max(depth.values(), default=1), 1)
need = np.zeros(max_depth + 1)
for child, parent in tree_parent.items():
    col = depth[child] if kids[child] else max_depth if depth[parent] == max_depth - 1 else 0
    name = df[BRANCH].iloc[child]
    label_w = text_width(str(name), LABEL_FS * scale, bold=True) if pd.notna(name) else 0
    need[col] = max(need[col], label_w + half[parent] + half[child] + (TRUNK_GAP + LEAD + 16) * scale)
need[0] = 0
spare = x_term - x_root - need.sum()
col_w = need + spare / max_depth if spare >= 0 else need * (x_term - x_root) / need.sum()
col_w[0] = 0
col_x = x_root + np.cumsum(col_w)
x = {node: x_term if not kids[node] else col_x[depth[node]] for node in order}
y = {node: TOP + (row[node] + 0.5) * row_h for node in order}


def svg_text(tx, ty, text, size, fill, weight="normal", anchor="middle", style="normal"):
    return (
        f'<text x="{tx:.1f}" y="{ty:.1f}" font-size="{size:.1f}" font-weight="{weight}" font-style="{style}"'
        f' text-anchor="{anchor}" fill="{fill}" font-family="{FONT}">{esc(text)}</text>'
    )


def shape(node_kind, sx, sy, size, fill):
    edge = f'fill="{fill}" stroke="{PAGE_BG}" stroke-width="{4 * scale:.1f}"'
    if node_kind == DECISION:
        box = f'x="{sx - size:.1f}" y="{sy - size:.1f}" width="{2 * size:.1f}" height="{2 * size:.1f}"'
        return f'<rect {box} rx="8" {edge}/>'
    if node_kind == CHANCE:
        return f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{size:.1f}" {edge}/>'
    corners = f"{sx - size:.1f},{sy - size:.1f} {sx - size:.1f},{sy + size:.1f} {sx + size:.1f},{sy:.1f}"
    return f'<polygon points="{corners}" {edge}/>'


def payoff_color(value):
    return GAIN if value > 0 else LOSS if value < 0 else INK_MUTED


def cross(cx, cy, size):
    arms = [(-size, -size, size, size), (-size, size, size, -size)]
    return "".join(
        f'<line x1="{cx + a:.1f}" y1="{cy + b:.1f}" x2="{cx + c:.1f}" y2="{cy + d:.1f}"'
        f' stroke="{LOSS}" stroke-width="{5 * scale:.1f}" stroke-linecap="round"/>'
        for a, b, c, d in arms
    )


# pygal draws the tree: every branch, pruning cross and node is a series of (x, -y)
# canvas points, each with its own color; the overlay only sets the text beside them.
# A series: (title, values, color, stroke width, stroke_style, show_dots, dots_size, fill, stroke)
series, overlay = [], []

# Branches: elbow runs, pruned ones first, dashed and muted, so the optimal route stays on top
branches = sorted(((node, child) for node in order for child in kids[node]), key=lambda b: on_path[b[1]])
for node, child in branches:
    trunk = x[node] + half[node] + TRUNK_GAP * scale
    run = [(x[node], -y[node]), (trunk, -y[node]), (trunk, -y[child]), (x[child], -y[child])]
    name = df[BRANCH].iloc[child]
    title = str(name) if pd.notna(name) else ""
    if on_path[child]:
        stroke = {"linejoin": "round", "linecap": "round"}
        series.append((title, run, GAIN, 7 * scale, stroke, False, 0, False, True))
    else:
        stroke = {"linejoin": "round", "dasharray": "16,11"}
        series.append((title, run, INK_MUTED, 4 * scale, stroke, False, 0, False, True))
        # Pruning mark: a cross on the branch's trunk end, two strokes split by a gap
        cx, cy, arm = trunk + 30 * scale, -y[child], 13 * scale
        strokes = [(cx - arm, cy - arm), (cx + arm, cy + arm), (None, None), (cx - arm, cy + arm), (cx + arm, cy - arm)]
        cap = {"linecap": "round"}
        series.append((f"{title} (pruned)", strokes, LOSS, 5 * scale, cap, False, 0, False, True))

    # Option name or outcome above the branch's own run, its probability below
    start = trunk + LEAD * scale
    room = x[child] - half[child] - 16 * scale - start
    if pd.notna(name) and room > 0:
        size = min(LABEL_FS * scale, room / (0.66 * max(len(str(name)), 1)))
        color, weight = (INK, "bold") if on_path[child] else (INK_MUTED, "normal")
        overlay.append(svg_text(start, y[child] - 16 * scale, name, size, color, weight, "start"))
    if np.isfinite(prob[child]):
        color = CHANCE_FILL if on_path[child] else INK_MUTED
        below = y[child] + (16 + 0.8 * PROB_FS) * scale
        overlay.append(
            svg_text(start, below, f"p = {prob[child]:g}", PROB_FS * scale, color, "normal", "start", "italic")
        )

# Nodes: a chance node is a pygal dot; a decision square and a terminal triangle are
# filled closed runs that start and end at the node's centre, whose dot (in the
# node's own color) carries the hover tooltip. EMV inside decision and chance nodes,
# the payoff beside each terminal.
for node in order:
    caption = df[NODE].iloc[node]
    caption = str(caption) if pd.notna(caption) else ""
    tip = f"EMV {labels[node]}"
    if kind[node] == DECISION and best.get(node) is not None:
        tip += f" · best option: {df[BRANCH].iloc[best[node]]}"
    fill = {DECISION: DECISION_FILL, CHANCE: CHANCE_FILL}.get(kind[node], payoff_color(emv[node]))
    sx, sy, s = x[node], -y[node], half[node]
    centre = {"value": (sx, sy), "label": caption, "formatter": lambda _, t=tip: t}
    if kind[node] == CHANCE:
        series.append((caption, [centre], fill, 0, None, True, s, False, False))
    else:
        corners = [(sx - s, sy + s), (sx + s, sy + s), (sx + s, sy - s), (sx - s, sy - s)]
        if kind[node] == TERMINAL:
            corners = [(sx - s, sy + s), (sx + s, sy), (sx - s, sy - s)]
        outline = [{"value": c, "node": {"r": 0}} for c in [*corners, corners[0]]]
        centre["node"] = {"r": 0.45 * s}
        values = [centre, *outline, {"value": (sx, sy), "node": {"r": 0}}]
        series.append((caption, values, fill, 0, None, True, 0, True, True))
    if kind[node] in (DECISION, CHANCE):
        ink = LIGHT_ON_FILL if kind[node] == DECISION else DARK_ON_FILL
        overlay.append(svg_text(x[node], y[node] + 0.36 * node_fs, labels[node], node_fs, ink, "bold"))
    if not kids[node]:
        beside = x[node] + half[node] + 20 * scale
        color = payoff_color(emv[node])
        overlay.append(svg_text(beside, y[node] + 0.36 * payoff_fs, labels[node], payoff_fs, color, "bold", "start"))

# Subtitle: the rollback's answer at the first root, stated only when it is a decision
root = order[0] if order else None
if root is not None and kind[root] == DECISION and best.get(root) is not None:
    choice = df[BRANCH].iloc[best[root]]
    overlay.append(svg_text(W / 2, 150, f"Optimal first choice: {choice} · EMV {labels[root]}", 44, INK_SOFT))

# Key row: one entry per encoding the tree uses, with glyphs drawn like the marks
signs = [payoff_color(emv[n]) for n in leaves if kind[n] == TERMINAL and np.isfinite(emv[n])]
entries = []
if any(kind[n] == DECISION for n in order):
    entries.append(([shape(DECISION, 20, 0, 20, DECISION_FILL)], 40, "Decision: EMV"))
if any(kind[n] == CHANCE for n in order):
    entries.append(([shape(CHANCE, 22, 0, 22, CHANCE_FILL)], 44, "Chance: EMV"))
if signs:
    tones = [color for color in (GAIN, LOSS, INK_MUTED) if color in signs]
    glyphs = [shape(TERMINAL, 20 + 46 * k, 0, 20, tone) for k, tone in enumerate(tones)]
    entries.append((glyphs, 46 * len(tones) - 6, f"Terminal: {PAYOFF}"))
if any(on_path[n] for n in tree_parent):
    entries.append(([f'<path d="M 0,0 H 80" stroke="{GAIN}" stroke-width="7"/>'], 80, "Optimal strategy"))
if not all(on_path.values()):
    dashed = f'<path d="M 0,0 H 80" stroke="{INK_MUTED}" stroke-width="4" stroke-dasharray="16,11"/>'
    entries.append(([dashed, cross(28, 0, 11)], 80, "Pruned branch"))
key_fs = KEY_FS
widths = [glyph_w + 18 + text_width(text, key_fs) for _, glyph_w, text in entries]
total = sum(widths) + 70 * max(len(entries) - 1, 0)
if total > W - LEFT - RIGHT:
    key_fs *= (W - LEFT - RIGHT) / total
    widths = [glyph_w + 18 + text_width(text, key_fs) for _, glyph_w, text in entries]
    total = sum(widths) + 70 * max(len(entries) - 1, 0)
kx = (W - total) / 2
for (glyphs, glyph_w, text), width in zip(entries, widths, strict=True):
    overlay.append(f'<g transform="translate({kx:.1f},{H - 80})">{"".join(glyphs)}</g>')
    overlay.append(svg_text(kx + glyph_w + 18, H - 80 + 0.36 * key_fs, text, key_fs, INK_SOFT, "normal", "start"))
    kx += width + 70

# Chart: an XY whose ranges make one data unit one canvas pixel. The plot box starts
# below the title (margin + title line + spacing) and pygal pads each range by
# Box.margin of its span on both sides, so the ranges are set to cancel that padding.
plot_x0, plot_y0 = MARGIN, MARGIN + TITLE_FS + SPACING
plot_w, plot_h = W - 2 * MARGIN, H - plot_y0 - MARGIN
pad = pygal.view.Box.margin
span_x, span_y = plot_w / (1 + 2 * pad), plot_h / (1 + 2 * pad)
x_lo = plot_x0 + pad * span_x
y_hi = -plot_y0 - pad * span_y
# Stroke width per series: pygal's own .reactive rule sets the width on every line,
# so a series' width goes in as a rule on that series' lines (0 for filled shapes)
widths = "".join(
    f".serie-{i} .line.reactive {{ stroke-width: {width:.1f} !important }}"
    for i, (_, _, _, width, *_) in enumerate(series)
)
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=[color for _, _, color, *_ in series],
    opacity="1",
    opacity_hover="0.85",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    title_font_size=TITLE_FS,
    tooltip_font_size=40,
    font_family=FONT,
)
chart = pygal.XY(
    width=W,
    height=H,
    style=style,
    title="tree-decision · python · pygal · anyplot.ai",
    xrange=(x_lo, x_lo + span_x),
    range=(y_hi - span_y, y_hi),
    allow_interruptions=True,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    margin=MARGIN,
    spacing=SPACING,
    css=["file://style.css", "file://graph.css", f"inline:{widths}"],
)
for title, values, _, _, stroke_style, show_dots, dots_size, fill, stroke in series:
    chart.add(
        title, values, stroke_style=stroke_style, show_dots=show_dots, dots_size=dots_size, fill=fill, stroke=stroke
    )
svg = chart.render(is_unicode=True).replace("</svg>", "".join(overlay) + "</svg>")

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=W, output_height=H)
