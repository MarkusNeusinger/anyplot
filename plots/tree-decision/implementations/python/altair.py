""" anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: altair 6.3.0 | Python 3.14.10
Quality: 90/100 | Updated: 2026-11-30
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
PRUNE_RED = IMPRINT_PALETTE[4]  # semantic anchor: rejected branch

# Constants
# Node type -> (Imprint color, Vega shape): square decision, circle chance, right-pointing triangle terminal
NODE_STYLE = {
    "decision": (IMPRINT_PALETTE[0], "square"),
    "chance": (IMPRINT_PALETTE[1], "circle"),
    "terminal": (IMPRINT_PALETTE[2], "triangle-right"),
}
PRUNED_OPACITY = 0.40
LEAF_GAP = 1.0  # extra vertical space between the leaves of different chance nodes

# Column constants
NODE_ID = "Node"  # role: node_id
NODE_TYPE = "Node type"  # role: node_type
PARENT_ID = "Parent node"  # role: parent_id
BRANCH_LABEL = "Branch"  # role: branch_label
PROBABILITY = "Probability"  # role: probability
PAYOFF = "Payoff (thousand USD)"  # role: payoff
EMV = "EMV (thousand USD)"  # role: emv
PRUNED = "Pruned"  # role: pruned

# Data: replace this block with your own tree, one row per node, parents listed before children
df = pd.DataFrame(
    {
        NODE_ID: ["D1", "C1", "C2", "T1", "T2", "T3", "T4", "T5", "T6"],
        NODE_TYPE: ["decision", "chance", "chance"] + ["terminal"] * 6,
        PARENT_ID: [None, "D1", "D1", "C1", "C1", "C1", "C2", "C2", "C2"],
        BRANCH_LABEL: [
            "",
            "Invest Large",
            "Invest Small",
            "High demand",
            "Moderate demand",
            "Low demand",
            "High demand",
            "Moderate demand",
            "Low demand",
        ],
        PROBABILITY: [np.nan, np.nan, np.nan, 0.40, 0.35, 0.25, 0.40, 0.35, 0.25],
        PAYOFF: [np.nan] * 3 + [300.0, 120.0, -40.0, 180.0, 90.0, 20.0],
        EMV: [152.0, 152.0, 108.5] + [np.nan] * 6,
        PRUNED: [False, False, True, False, False, False, True, True, True],
    }
)

# Plot: tree layout from the structure (depth -> x, leaf order -> y, parents centred on their children)
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
tree = df.reset_index(drop=True)
ids = tree[NODE_ID].tolist()
parents = [None if pd.isna(p) else p for p in tree[PARENT_ID]]
parent_ids = {p for p in parents if p is not None}

depth = {}
for node, parent in zip(ids, parents, strict=False):
    depth[node] = 0 if parent is None else depth.get(parent, 0) + 1

ypos, slot, last_parent = {}, 0.0, None
for node, parent in zip(ids, parents, strict=False):
    if node in parent_ids:
        continue
    if ypos and parent != last_parent:
        slot += LEAF_GAP
    ypos[node] = slot
    last_parent = parent
    slot += 1.0
for node in reversed(ids):
    kids = [k for k, parent in zip(ids, parents, strict=False) if parent == node and k in ypos]
    if kids:
        ypos[node] = float(np.mean([ypos[k] for k in kids]))

tree["x"] = [depth[n] for n in ids]
tree["y"] = [ypos.get(n, np.nan) for n in ids]
tree["px"] = [depth.get(p, np.nan) for p in parents]
tree["py"] = [ypos.get(p, np.nan) for p in parents]
tree["has_parent"] = [p is not None for p in parents]
tree["alpha"] = np.where(tree[PRUNED], PRUNED_OPACITY, 1.0)
tree["emv_text"] = tree[EMV].map(lambda v: "" if pd.isna(v) else f"${v:g}K")
tree["payoff_text"] = tree[PAYOFF].map(lambda v: "" if pd.isna(v) else f"{'-' if v < 0 else ''}${abs(v):g}K")
tree["info"] = (
    tree[NODE_TYPE].astype(str).str.capitalize()
    + " | "
    + tree["emv_text"].where(tree["emv_text"] != "", "payoff " + tree["payoff_text"])
    + np.where(tree[PRUNED], " | pruned", " | on optimal path")
)

edges = tree[tree["has_parent"]].copy()
edges["tx"] = (edges["px"] + edges["x"]) / 2
edges["ty"] = (edges["py"] + edges["y"]) / 2
# A branch without a probability leaves a decision node and carries the option name
from_decision = edges[PROBABILITY].isna()
edges["edge_text"] = np.where(from_decision, edges[BRANCH_LABEL], edges[PROBABILITY].map(lambda p: f"{p:.2f}"))
# Cross on every rejected option of a decision node, a third of the way along the branch
rejected = edges[from_decision & edges[PRUNED]].copy()
rejected["cx"] = rejected["px"] + 0.3 * (rejected["x"] - rejected["px"])
rejected["cy"] = rejected["py"] + 0.3 * (rejected["y"] - rejected["py"])

# Scales: x and y in tree units, y inverted so the first leaf is on top
active = tree[~tree[PRUNED]]
x_scale = alt.Scale(domain=[tree["x"].min() - 0.3, tree["x"].max() + 0.75])
y_scale = alt.Scale(domain=[tree["y"].max() + 0.6, tree["y"].min() - 0.8])
x_enc = alt.X("x:Q", scale=x_scale, axis=None)
y_enc = alt.Y("y:Q", scale=y_scale, axis=None)
opacity = alt.Opacity("alpha:Q", scale=None)

# Panel behind the optimal path
panel = pd.DataFrame(
    {
        "x": [tree["x"].min() - 0.22],
        "x2": [tree["x"].max() + 0.68],
        "y": [active["y"].min() - 0.55],
        "y2": [active["y"].max() + 0.55],
    }
)
optimal_bg = (
    alt.Chart(panel)
    .mark_rect(cornerRadius=14, color=ELEVATED_BG, opacity=0.85, stroke=INK_SOFT, strokeWidth=1.0, strokeDash=[5, 4])
    .encode(x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q")
)
optimal_label = (
    alt.Chart(panel)
    .mark_text(fontSize=15, fontStyle="italic", fontWeight="bold", color=INK_MUTED, align="right", dx=-14, dy=-12)
    .encode(
        x=alt.X("x2:Q", scale=x_scale, axis=None),
        y=alt.Y("y2:Q", scale=y_scale, axis=None),
        text=alt.value("optimal path"),
    )
)

# Branches: solid for the optimal route, dashed and faint for pruned ones
active_lines = (
    alt.Chart(edges[~edges[PRUNED]])
    .mark_rule(strokeWidth=3.0, color=INK)
    .encode(x=x_enc, y=y_enc, x2="px:Q", y2="py:Q")
)
pruned_lines = (
    alt.Chart(edges[edges[PRUNED]])
    .mark_rule(strokeWidth=2.0, strokeDash=[8, 6], opacity=PRUNED_OPACITY, color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, x2="px:Q", y2="py:Q")
)
pruned_cross = (
    alt.Chart(rejected)
    .mark_text(fontSize=30, fontWeight="bold", color=PRUNE_RED, text="✕")
    .encode(x=alt.X("cx:Q", scale=x_scale, axis=None), y=alt.Y("cy:Q", scale=y_scale, axis=None))
)

# Nodes: shape and color by node type, one legend for both
hover = alt.selection_point(on="pointerover", fields=[NODE_ID], empty=False)
node_types = list(NODE_STYLE)
nodes = (
    alt.Chart(tree)
    .mark_point(filled=True, fillOpacity=1, stroke=INK, strokeWidth=2.0)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            NODE_TYPE.translate(ESCAPE),
            type="nominal",
            title=None,
            sort=None,
            scale=alt.Scale(domain=node_types, range=[NODE_STYLE[t][0] for t in node_types]),
            legend=alt.Legend(
                orient="bottom",
                labelExpr="upper(slice(datum.label, 0, 1)) + slice(datum.label, 1) + ' node'",
                direction="horizontal",
                symbolSize=420,
                symbolOpacity=1,
                symbolStrokeColor=INK,
                symbolStrokeWidth=2.0,
            ),
        ),
        shape=alt.Shape(
            NODE_TYPE.translate(ESCAPE),
            type="nominal",
            title=None,
            sort=None,
            scale=alt.Scale(domain=node_types, range=[NODE_STYLE[t][1] for t in node_types]),
        ),
        opacity=opacity,
        size=alt.condition(hover, alt.value(1500), alt.value(1200)),
        tooltip=[alt.Tooltip(NODE_ID.translate(ESCAPE), title=NODE_ID), alt.Tooltip("info:N", title="Info")],
    )
    .add_params(hover)
)

# Labels: EMV above decision/chance nodes, payoff and outcome name beside terminals
emv_labels = (
    alt.Chart(tree[tree["emv_text"] != ""])
    .mark_text(fontSize=16, fontWeight="bold", dy=-30, color=INK)
    .encode(x=x_enc, y=y_enc, text="emv_text:N")
)
payoff_labels = (
    alt.Chart(tree[tree["payoff_text"] != ""])
    .mark_text(fontSize=16, fontWeight="bold", dx=30, dy=-7, align="left", color=INK)
    .encode(x=x_enc, y=y_enc, text="payoff_text:N", opacity=opacity)
)
outcome_labels = (
    alt.Chart(tree[tree["payoff_text"] != ""])
    .mark_text(fontSize=13, dx=30, dy=11, align="left", color=INK_MUTED)
    .encode(x=x_enc, y=y_enc, text=alt.Text(BRANCH_LABEL.translate(ESCAPE), type="nominal"), opacity=opacity)
)

# Branch labels sit above their branch: left of the midpoint on rising branches, right of it on falling ones
edge_labels = [
    alt.Chart(edges[(edges["y"] < edges["py"]) == rising])
    .mark_text(fontSize=14, fontWeight="bold", dx=dx, dy=-12, align=align, color=INK)
    .encode(
        x=alt.X("tx:Q", scale=x_scale, axis=None),
        y=alt.Y("ty:Q", scale=y_scale, axis=None),
        text="edge_text:N",
        opacity=opacity,
    )
    for rising, dx, align in [(True, -8, "right"), (False, 8, "left")]
]

chart = (
    alt.layer(
        optimal_bg,
        active_lines,
        pruned_lines,
        pruned_cross,
        nodes,
        emv_labels,
        payoff_labels,
        outcome_labels,
        *edge_labels,
        optimal_label,
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "tree-decision · python · altair · anyplot.ai", fontSize=18, color=INK, anchor="start", offset=12
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_legend(labelFontSize=15, labelColor=INK_SOFT, padding=4)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
