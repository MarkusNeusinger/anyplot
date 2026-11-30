""" anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 88/100 | Updated: 2026-11-30
"""

import os
import sys


# Remove the script's own directory from sys.path so 'plotnine' resolves to the
# installed library and not this file (which shares the library's name).
sys.path = [p for p in sys.path if not p.endswith("implementations/python")]

import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_fixed,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_shape_manual,
    theme,
    theme_void,
    xlim,
    ylim,
)


# Theme tokens (Imprint palette — default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Node type colors: Decision→green(1), Chance→lavender(2), Terminal→blue(3)
NODE_COLORS = {
    "Decision": IMPRINT_PALETTE[0],  # #009E73 brand green
    "Chance": IMPRINT_PALETTE[1],  # #C475FD lavender
    "Terminal": IMPRINT_PALETTE[2],  # #4467A3 blue
}
# Decision = square, chance = circle, terminal = right-pointing triangle
NODE_SHAPES = {"Decision": "s", "Chance": "o", "Terminal": ">"}
# Matte red (position 5) — semantic anchor for rejected/pruned branches
PRUNE_COLOR = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
NODE_ID = "Node"  # role: node_id
NODE_TYPE = "Node Type"  # role: node_type
PARENT_ID = "Parent"  # role: parent_id
BRANCH_LABEL = "Branch"  # role: branch_label
PROBABILITY = "Probability"  # role: probability
PAYOFF = "Payoff (thousand USD)"  # role: payoff
PRUNED = "Pruned"  # role: pruned

# Data: replace this block with your own tree, one row per node, parents listed before their children
df = pd.DataFrame(
    {
        NODE_ID: [
            "root",
            "launch",
            "high",
            "low",
            "pivot",
            "recover",
            "norecover",
            "cut",
            "license",
            "accept",
            "reject",
        ],
        NODE_TYPE: [
            "Decision",
            "Chance",
            "Terminal",
            "Decision",
            "Chance",
            "Terminal",
            "Terminal",
            "Terminal",
            "Chance",
            "Terminal",
            "Terminal",
        ],
        PARENT_ID: [None, "root", "launch", "launch", "low", "pivot", "pivot", "low", "root", "license", "license"],
        BRANCH_LABEL: [
            None,
            "Launch Product",
            "High Demand",
            "Low Demand",
            "Pivot Strategy",
            "Recovery",
            "No Recovery",
            "Cut Losses",
            "License IP",
            "Accepted",
            "Rejected",
        ],
        PROBABILITY: [None, None, 0.6, 0.4, None, 0.5, 0.5, None, None, 0.7, 0.3],
        PAYOFF: [None, None, 500, None, None, 200, -100, -50, None, 250, 30],
        PRUNED: [False, False, False, False, False, False, False, True, True, True, True],
    }
)

# Plot: reads only df and the constants above
tree = df.drop_duplicates(NODE_ID).set_index(NODE_ID)
children = {}
for node, parent in tree[PARENT_ID].items():
    if pd.notna(parent):
        children.setdefault(parent, []).append(node)

# Layout: depth gives x, terminals are spread evenly from top to bottom, parents sit between their children
LEVEL_GAP, LEAF_GAP = 3.1, 1.9
depth = {}
for node, parent in tree[PARENT_ID].items():
    depth[node] = depth[parent] + 1 if parent in depth else 0
leaves = [node for node in tree.index if node not in children]
ypos = {leaf: (len(leaves) - 1 - i) * LEAF_GAP for i, leaf in enumerate(leaves)}

# EMV rollback: chance = probability-weighted sum, decision = best option, terminal = payoff
emv = {}
for node in reversed(tree.index.tolist()):
    kids = children.get(node, [])
    if not kids:
        emv[node] = float(pd.to_numeric(tree.loc[node, PAYOFF]))
        continue
    ypos[node] = sum(ypos[k] for k in kids) / len(kids)
    if tree.loc[kids, PROBABILITY].notna().all():
        emv[node] = sum(tree.loc[k, PROBABILITY] * emv[k] for k in kids)
    else:
        emv[node] = max(emv[k] for k in kids)

nodes = tree.reset_index()
nodes["x"] = nodes[NODE_ID].map(depth) * LEVEL_GAP
nodes["y"] = nodes[NODE_ID].map(ypos)
nodes["emv"] = nodes[NODE_ID].map(emv).astype(float)
nodes["value"] = [
    "" if pd.isna(v) else f"{'-' if v < 0 else ''}${abs(v):.0f}K" if node in leaves else f"EMV: ${v:.0f}K"
    for node, v in zip(nodes[NODE_ID], nodes["emv"], strict=True)
]

emv_nodes = nodes[~nodes[NODE_ID].isin(leaves)].copy()
emv_nodes["lx"] = emv_nodes["x"] + emv_nodes[PARENT_ID].notna().map({True: 0.0, False: 0.0})
emv_nodes["ly"] = emv_nodes["y"] + emv_nodes[PARENT_ID].notna().map({True: 1.0, False: -1.3})

terminal_nodes = nodes[nodes[NODE_ID].isin(leaves)].copy()
terminal_nodes["lx"] = terminal_nodes["x"] + 0.7
terminal_nodes["ly"] = terminal_nodes["y"]

# One edge per non-root node, from its parent
edges = nodes[nodes[PARENT_ID].notna()].copy()
edges["xend"] = edges["x"]
edges["yend"] = edges["y"]
edges["x"] = edges[PARENT_ID].map(depth) * LEVEL_GAP
edges["y"] = edges[PARENT_ID].map(ypos)
edges["branch_label"] = [
    label if pd.isna(p) else f"{label}\n(p={p:.2f})"
    for label, p in zip(edges[BRANCH_LABEL], edges[PROBABILITY], strict=True)
]

# Midpoint label positions with offsets above/below the branch
rising = edges["yend"] > edges["y"]
share = rising.map({True: 0.3, False: 0.5})
edges["lx"] = edges["x"] + share * (edges["xend"] - edges["x"])
edges["ly"] = edges["y"] + share * (edges["yend"] - edges["y"]) + rising.map({True: 1.5, False: -1.1})
edges.loc[edges[PRUNED], "lx"] -= 0.3

# Active branches carry the optimal path: they get the glow
active = edges[~edges[PRUNED]].copy()
pruned_edges = edges[edges[PRUNED]].copy()

prune_marks = pruned_edges.copy()
prune_marks["mx"] = (prune_marks["x"] + prune_marks["xend"]) / 2 - 0.3
prune_marks["my"] = (prune_marks["y"] + prune_marks["yend"]) / 2
prune_marks["mark"] = "✕"

# Callout: points at the first chosen branch from the root
first_active = active.iloc[0]
callout_x, callout_y = first_active["x"] + 0.2, nodes["y"].max() + 1.5

# Title — 46 chars, under 67-char baseline → 12pt default is fine
title = "tree-decision · python · plotnine · anyplot.ai"
best = emv[tree.index[0]]

plot = (
    ggplot()
    # Optimal path glow — brand green tint behind the winning branches
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=active,
        size=6,
        color=IMPRINT_PALETTE[0],
        alpha=0.13,
        lineend="round",
    )
    # Active branches — solid, full opacity
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=active, size=1.6, color=INK, lineend="round")
    # Pruned branches — dashed, muted
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=pruned_edges,
        size=0.8,
        color=INK_MUTED,
        linetype="dashed",
        alpha=0.5,
    )
    # Prune marks — matte red (Imprint semantic anchor for bad/rejected)
    + geom_text(aes(x="mx", y="my", label="mark"), data=prune_marks, size=10, color=PRUNE_COLOR, fontweight="bold")
    # Active branch labels
    + geom_text(aes(x="lx", y="ly", label="branch_label"), data=active, size=8, color=INK_SOFT, ha="center")
    # Pruned branch labels — muted to de-emphasise
    + geom_text(aes(x="lx", y="ly", label="branch_label"), data=pruned_edges, size=8, color=INK_MUTED, ha="center")
    # Node outer ring — thin border for definition against both themes
    + geom_point(aes(x="x", y="y", shape=NODE_TYPE), data=nodes, size=13, color=INK, fill=INK, stroke=0.5)
    # Node fill — Imprint palette by node type
    + geom_point(aes(x="x", y="y", color=NODE_TYPE, shape=NODE_TYPE), data=nodes, size=11)
    # EMV labels at decision/chance nodes
    + geom_text(aes(x="lx", y="ly", label="value"), data=emv_nodes, size=8, color=INK, ha="center", fontweight="bold")
    # Payoff labels at terminal nodes
    + geom_text(
        aes(x="lx", y="ly", label="value"), data=terminal_nodes, size=8, color=INK_SOFT, ha="left", fontweight="bold"
    )
    # Optimal path annotation
    + annotate(
        "text",
        x=callout_x,
        y=callout_y,
        label="★ Optimal Path",
        size=8,
        color=IMPRINT_PALETTE[0],
        fontweight="bold",
        ha="left",
    )
    + annotate(
        "segment",
        x=callout_x + 0.4,
        y=callout_y - 0.3,
        xend=first_active["xend"] - 0.7,
        yend=first_active["yend"] + 0.3,
        size=0.8,
        color=IMPRINT_PALETTE[0],
        alpha=0.7,
    )
    + scale_color_manual(values=NODE_COLORS, name=NODE_TYPE)
    + scale_shape_manual(values=NODE_SHAPES, name=NODE_TYPE)
    + guides(color=guide_legend(override_aes={"size": 8}))
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", ha="center", color=INK),
        plot_subtitle=element_text(size=9, ha="center", color=INK_SOFT),
        legend_position=(0.5, 0.03),
        legend_direction="horizontal",
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key_size=16,
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=0.02,
    )
    + labs(
        title=title, subtitle=f"Product Launch vs. License IP — EMV Rollback Analysis (Optimal: Launch → ${best:.0f}K)"
    )
    + coord_fixed(ratio=0.65)
    + xlim(nodes["x"].min() - 0.5, nodes["x"].max() + 2.0)
    + ylim(nodes["y"].min() - 2.0, nodes["y"].max() + 2.0)
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
