"""anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_rect,
    element_text,
    geom_label,
    geom_point,
    geom_polygon,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COL_DECISION = IMPRINT_PALETTE[0]  # brand green — always first series
COL_CHANCE = IMPRINT_PALETTE[3]  # ochre — warm tone fits probability/uncertainty
COL_TERMINAL = IMPRINT_PALETTE[2]  # blue — neutral outcome nodes
PRUNE_RED = IMPRINT_PALETTE[4]  # semantic red for pruning (rejected branches)

# Constants
DECISION, CHANCE = "decision", "chance"  # node types drawn as squares and circles; a leaf is a terminal triangle

# Columns: set these to your table's column names
NODE_ID = "Node"  # role: node_id
NODE_TYPE = "Node type"  # role: node_type
PARENT_ID = "Parent"  # role: parent_id
BRANCH_LABEL = "Branch"  # role: branch_label
PROBABILITY = "Probability"  # role: probability
PAYOFF = "Payoff ($K)"  # role: payoff
EMV = "EMV ($K)"  # role: emv
PRUNED = "Pruned"  # role: pruned

# Data: replace this block with your own table, one row per node, parents listed before their
# children and siblings in top-to-bottom order, for example df = pd.read_csv("tree.csv")
# Two-stage product launch; EMV rollback:
#   C2 = 0.6 x 600 + 0.4 x 200 = 440;  D2 = max(C2 440, Maintain 350) = 440
#   C1 = 0.3 x 900 + 0.5 x D2 440 + 0.2 x (-200) = 450;  D1 = max(C1 450, License 250) = 450
df = pd.DataFrame(
    [
        ("D1", "decision", None, None, None, None, 450, False),
        ("C1", "chance", "D1", "Launch Product", None, None, 450, False),
        ("T1", "terminal", "C1", "Strong", 0.3, 900, None, False),
        ("D2", "decision", "C1", "Moderate", 0.5, None, 440, False),
        ("C2", "chance", "D2", "Scale Up", None, None, 440, False),
        ("T4", "terminal", "C2", "Success", 0.6, 600, None, False),
        ("T5", "terminal", "C2", "Setback", 0.4, 200, None, False),
        ("T3", "terminal", "D2", "Maintain", None, 350, None, True),
        ("T2", "terminal", "C1", "Weak", 0.2, -200, None, False),
        ("T6", "terminal", "D1", "License Tech", None, 250, None, True),
    ],
    columns=[NODE_ID, NODE_TYPE, PARENT_ID, BRANCH_LABEL, PROBABILITY, PAYOFF, EMV, PRUNED],
)

# Plot
X_STEP, Y_STEP = 6.0, 2.2  # tree layout: column spacing per depth, row spacing per terminal
ELBOW = 1.6  # distance from a parent to the vertical part of its elbow connectors
RECT_HALF, TRI_W, TRI_H = 0.55, 0.55, 0.38  # node glyph half-sizes in layout units


def money(v):
    """Format a value given in thousand USD, empty when missing."""
    return "" if pd.isna(v) else f"{'-' if v < 0 else ''}${abs(v):,.0f}K"


# Tree layout: x from depth, terminals evenly spaced top to bottom, parents centred on their children
depth, y_of = {}, {}
known = set(df[NODE_ID])
df = df.copy()
df[PARENT_ID] = df[PARENT_ID].where(df[PARENT_ID].isin(known))  # an unknown parent makes a root
for nid, pid in zip(df[NODE_ID], df[PARENT_ID], strict=True):
    depth[nid] = 0 if pd.isna(pid) else depth[pid] + 1
children = df.groupby(PARENT_ID, sort=False)[NODE_ID].apply(list).to_dict()
leaf_ids = [nid for nid in df[NODE_ID] if nid not in children]
for k, nid in enumerate(leaf_ids):
    y_of[nid] = Y_STEP * (len(leaf_ids) - 1 - k) + 2.5
for nid in reversed(df[NODE_ID].tolist()):
    if nid not in y_of:
        kids = [y_of[c] for c in children[nid]]
        y_of[nid] = (max(kids) + min(kids)) / 2
nodes = df.assign(x=df[NODE_ID].map(depth) * X_STEP, y=df[NODE_ID].map(y_of)).set_index(NODE_ID, drop=False)
x_max, y_max = nodes["x"].max(), nodes["y"].max()

# Elbow connectors (horizontal → vertical → horizontal), branch labels and pruning marks
active_segs, pruned_segs, branch_labels, prune_marks, stubbed = [], [], [], [], set()
for _, c in nodes[nodes[PARENT_ID].notna()].iterrows():
    p = nodes.loc[c[PARENT_ID]]
    mx = p["x"] + ELBOW
    ex = c["x"] - TRI_W if c[NODE_ID] in leaf_ids else c["x"] - RECT_HALF
    segs = [] if p[NODE_ID] in stubbed else [{"x": p["x"], "y": p["y"], "xend": mx, "yend": p["y"]}]
    stubbed.add(p[NODE_ID])
    segs += [{"x": mx, "y": p["y"], "xend": mx, "yend": c["y"]}, {"x": mx, "y": c["y"], "xend": c["x"], "yend": c["y"]}]
    (pruned_segs if c[PRUNED] else active_segs).extend(segs)
    text = c[BRANCH_LABEL] if pd.isna(c[PROBABILITY]) else f"{c[BRANCH_LABEL]}\n({c[PROBABILITY]:.1f})"
    branch_labels.append(
        {"x": (mx + ex) / 2, "y": c["y"] + 0.85, "label": text, "after_chance": p[NODE_TYPE] == CHANCE}
    )
    if c[PRUNED]:
        cx, d = (mx + ex) / 2, 0.3
        prune_marks += [
            {"x": cx - d, "y": c["y"] - d, "xend": cx + d, "yend": c["y"] + d},
            {"x": cx - d, "y": c["y"] + d, "xend": cx + d, "yend": c["y"] - d},
        ]
seg_cols = ["x", "y", "xend", "yend"]
df_active = pd.DataFrame(active_segs, columns=seg_cols)
df_pruned = pd.DataFrame(pruned_segs, columns=seg_cols)
df_prune = pd.DataFrame(prune_marks, columns=seg_cols)
df_labels = pd.DataFrame(branch_labels, columns=["x", "y", "label", "after_chance"])
df_prob, df_dec = df_labels[df_labels["after_chance"]], df_labels[~df_labels["after_chance"]]

# Node glyphs: squares (decision), circles (chance), right-pointing triangles (terminal)
decision = nodes[nodes[NODE_TYPE] == DECISION]
df_dec_rects = pd.DataFrame(
    {
        "xmin": decision["x"] - RECT_HALF,
        "xmax": decision["x"] + RECT_HALF,
        "ymin": decision["y"] - RECT_HALF,
        "ymax": decision["y"] + RECT_HALF,
    }
)
df_chance = nodes[nodes[NODE_TYPE] == CHANCE]
tri_polys = []
for nid, r in nodes[nodes[NODE_ID].isin(leaf_ids)].iterrows():
    tri_polys += [
        {"x": r["x"] - TRI_W, "y": r["y"] + TRI_H, "group": nid},
        {"x": r["x"] - TRI_W, "y": r["y"] - TRI_H, "group": nid},
        {"x": r["x"] + TRI_W * 0.6, "y": r["y"], "group": nid},
    ]
df_triangles = pd.DataFrame(tri_polys, columns=["x", "y", "group"])

# Value labels: EMV below non-terminal nodes, payoffs right of terminals
is_leaf = nodes[NODE_ID].isin(leaf_ids)
inner, leaves = nodes[~is_leaf], nodes[is_leaf]
df_emv = pd.DataFrame({"x": inner["x"], "y": inner["y"] - 1.0, "label": "EMV " + inner[EMV].map(money).astype(str)})
df_pay = pd.DataFrame({"x": leaves["x"] + 0.8, "y": leaves["y"], "label": leaves[PAYOFF].map(money).astype(str)})

# Manual legend, bottom right
lx, lby = x_max - X_STEP, 0.5
df_leg_labels = pd.DataFrame(
    {
        "x": lx + 0.8,
        "y": [lby + 1.95, lby + 1.3, lby + 0.65, lby],
        "label": ["Decision node", "Chance node", "Terminal node", "Pruned branch"],
    }
)
df_leg_rect = pd.DataFrame([{"xmin": lx - 0.3, "xmax": lx + 0.3, "ymin": lby + 1.95 - 0.3, "ymax": lby + 1.95 + 0.3}])
df_leg_chance = pd.DataFrame([{"x": lx, "y": lby + 1.3}])
df_leg_tri = pd.DataFrame(
    [
        {"x": lx - 0.28, "y": lby + 0.65 + 0.18, "group": "lt"},
        {"x": lx - 0.28, "y": lby + 0.65 - 0.18, "group": "lt"},
        {"x": lx + 0.22, "y": lby + 0.65, "group": "lt"},
    ]
)

df_leg_prune_line = pd.DataFrame([{"x": lx - 0.5, "y": lby, "xend": lx + 0.5, "yend": lby}])
d_leg = 0.2
df_leg_prune_cross = pd.DataFrame(
    [
        {"x": lx - d_leg, "y": lby - d_leg, "xend": lx + d_leg, "yend": lby + d_leg},
        {"x": lx - d_leg, "y": lby + d_leg, "xend": lx + d_leg, "yend": lby - d_leg},
    ]
)

# Subtle shading band behind every second tree stage
y_top = y_max + 2.0
bands = pd.DataFrame(
    [
        {"xmin": x - X_STEP / 2, "xmax": x + X_STEP / 2, "ymin": 0.0, "ymax": y_top}
        for x in sorted(nodes["x"].unique())[::2]
    ]
)

p = (
    ggplot()
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=bands,
        fill=INK,
        color="transparent",
        size=0,
        alpha=0.055,
    )
    # Active branches solid, pruned branches dashed and muted
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=df_active, size=0.7, color=INK)
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=df_pruned, size=0.4, color=INK_MUTED, linetype="dashed"
    )
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=df_prune, size=1.0, color=PRUNE_RED)
    # Nodes
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=df_dec_rects,
        fill=COL_DECISION,
        color=INK_SOFT,
        size=0.6,
    )
    + geom_point(aes(x="x", y="y"), data=df_chance, shape=21, size=7, fill=COL_CHANCE, color=INK_SOFT, stroke=1.2)
    + geom_polygon(aes(x="x", y="y", group="group"), data=df_triangles, fill=COL_TERMINAL, color=INK_SOFT, size=0.6)
    # Branch labels: probabilities italic, option names bold
    + geom_label(
        aes(x="x", y="y", label="label"),
        data=df_prob,
        size=4.5,
        color=INK_SOFT,
        fill=ELEVATED_BG,
        alpha=0.92,
        label_padding=0.28,
        label_r=0.15,
        label_size=0,
        fontface="italic",
    )
    + geom_label(
        aes(x="x", y="y", label="label"),
        data=df_dec,
        size=4.5,
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.92,
        label_padding=0.28,
        label_r=0.15,
        label_size=0.2,
        fontface="bold",
    )
    + geom_text(aes(x="x", y="y", label="label"), data=df_emv, size=4.5, color=INK, fontface="bold")
    + geom_text(aes(x="x", y="y", label="label"), data=df_pay, size=4.5, color=INK, fontface="bold", hjust=0)
    # Legend
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=df_leg_rect,
        fill=COL_DECISION,
        color=INK_SOFT,
        size=0.5,
    )
    + geom_point(aes(x="x", y="y"), data=df_leg_chance, shape=21, size=4, fill=COL_CHANCE, color=INK_SOFT, stroke=0.8)
    + geom_polygon(aes(x="x", y="y", group="group"), data=df_leg_tri, fill=COL_TERMINAL, color=INK_SOFT, size=0.4)
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=df_leg_prune_line,
        size=0.4,
        color=INK_MUTED,
        linetype="dashed",
    )
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=df_leg_prune_cross, size=1.0, color=PRUNE_RED)
    + geom_text(aes(x="x", y="y", label="label"), data=df_leg_labels, size=4, color=INK_SOFT, hjust=0)
    + scale_x_continuous(limits=[-X_STEP / 2, x_max + X_STEP / 2])
    + scale_y_continuous(limits=[0.0, y_top])
    + labs(
        title="tree-decision · python · letsplot · anyplot.ai",
        subtitle="Product Launch Strategy — Two-stage EMV rollback analysis",
    )
    + theme_void()
    + theme(
        plot_title=element_text(size=16, hjust=0.5, face="bold", color=INK),
        plot_subtitle=element_text(size=11, hjust=0.5, color=INK_SOFT, face="italic"),
        plot_margin=[30, 20, 15, 15],
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
    + ggsize(800, 450)
)

ggsave(p, f"plot-{THEME}.png", path=".", scale=4)
ggsave(p, f"plot-{THEME}.html", path=".")
