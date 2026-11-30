"""anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens — Imprint palette + theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette (canonical order — position 1 always first series)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

TERMINAL_POS = IMPRINT_PALETTE[2]  # #4467A3 blue — positive payoff terminals
TERMINAL_NEG = IMPRINT_PALETTE[4]  # #AE3030 matte red — semantic anchor for loss/negative
PRUNE_COLOR = IMPRINT_PALETTE[4]  # #AE3030 for X marks on pruned branches

PRUNED_ALPHA = 0.30  # faded markers of pruned nodes
PRUNED_TEXT_ALPHA = 0.85  # faded, still readable text of pruned nodes
NODE_TEXT = "#FFFDF6"  # warm white — legible inside colored node markers

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
STATE_NAME = {False: "optimal", True: "pruned"}  # branch state by pruned flag
BRANCH_STYLE = {
    "optimal": {"color": INK_SOFT, "linewidth": 2.5, "linestyle": "-", "alpha": 1.0},
    "pruned": {"color": INK_MUTED, "linewidth": 1.8, "linestyle": (0, (4, 2)), "alpha": 0.65},
}
# Non-terminal node kinds take these in order of first appearance: decision square, chance circle, ...
KIND_STYLES = [
    (IMPRINT_PALETTE[0], "s"),
    (IMPRINT_PALETTE[1], "o"),
    (IMPRINT_PALETTE[3], "D"),
    (IMPRINT_PALETTE[5], "p"),
]

# Column constants — one per spec role
NODE_ID = "node_id"  # role: node_id
NODE_TYPE = "node_type"  # role: node_type
PARENT_ID = "parent_id"  # role: parent_id
BRANCH_LABEL = "branch_label"  # role: branch_label
PROBABILITY = "probability"  # role: probability
PAYOFF = "payoff"  # role: payoff
EMV = "emv"  # role: emv
PRUNED = "pruned"  # role: pruned
LAYOUT_X = "layout_x"  # role: extra
LAYOUT_Y = "layout_y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("tree.csv")
# Two-stage R&D investment decision: invest or partner, then expand or hold after high demand; $K
df = pd.DataFrame(
    [
        ("D1", "decision", None, "", None, None, 118, False, 1.5, 3.95),
        ("C1", "chance", "D1", "Invest", None, None, 118, False, 6.5, 6.3),
        ("C2", "chance", "D1", "Partner", None, None, 80, True, 6.5, 1.6),
        ("D2", "decision", "C1", "High Demand", 0.6, None, 280, False, 12.5, 7.8),
        ("T1", "terminal", "C1", "Low Demand", 0.4, -125, None, False, 23.0, 4.8),
        ("T2", "terminal", "C2", "High Demand", 0.6, 150, None, True, 23.0, 2.4),
        ("T3", "terminal", "C2", "Low Demand", 0.4, -25, None, True, 23.0, 0.8),
        ("C3", "chance", "D2", "Expand", None, None, 280, False, 17.5, 9.0),
        ("T4", "terminal", "D2", "Hold", None, 220, None, True, 23.0, 6.6),
        ("T5", "terminal", "C3", "Strong Market", 0.6, 400, None, False, 23.0, 9.8),
        ("T6", "terminal", "C3", "Weak Market", 0.4, 100, None, False, 23.0, 8.2),
    ],
    columns=[NODE_ID, NODE_TYPE, PARENT_ID, BRANCH_LABEL, PROBABILITY, PAYOFF, EMV, PRUNED, LAYOUT_X, LAYOUT_Y],
)

# Plot
df[PRUNED] = df[PRUNED].fillna(False).astype(bool)
tree = df.to_dict("records")
node_map = {n[NODE_ID]: n for n in tree}
parent_ids = set(df[PARENT_ID].dropna())

# Branch table — sns.lineplot with units draws one polyline per branch, parent → elbow → child
SEGMENT = "_segment"
BRANCH_STATE = "_branch_state"
branch_rows = []
for node in tree:
    if node[PARENT_ID] not in node_map:
        continue
    parent = node_map[node[PARENT_ID]]
    px, py = parent[LAYOUT_X], parent[LAYOUT_Y]
    nx, ny = node[LAYOUT_X], node[LAYOUT_Y]
    mid_x = px + (nx - px) * 0.45
    state = STATE_NAME[node[PRUNED]]
    for x, y in [(px, py), (mid_x, ny), (nx, ny)]:
        branch_rows.append(
            {SEGMENT: f"{parent[NODE_ID]}-{node[NODE_ID]}", LAYOUT_X: x, LAYOUT_Y: y, BRANCH_STATE: state}
        )
branch_df = pd.DataFrame(branch_rows, columns=[SEGMENT, LAYOUT_X, LAYOUT_Y, BRANCH_STATE])

# Node table — sns.scatterplot with hue/style gives categorical shape + color encoding
CATEGORY = "_category"
node_df = df[[LAYOUT_X, LAYOUT_Y, PRUNED]].copy()
node_df[CATEGORY] = [
    str(n[NODE_TYPE]).capitalize()
    if n[NODE_ID] in parent_ids
    else ("Negative Payoff" if n[PAYOFF] < 0 else "Positive Payoff")
    for n in tree
]

kind_categories = [str(k).capitalize() for k in df.loc[df[NODE_ID].isin(parent_ids), NODE_TYPE].unique()]
marker_map = {"Positive Payoff": ">", "Negative Payoff": ">"}  # right-pointing triangles — terminals
color_map = {"Positive Payoff": TERMINAL_POS, "Negative Payoff": TERMINAL_NEG}
for i, kind in enumerate(kind_categories):
    color_map[kind], marker_map[kind] = KIND_STYLES[i % len(KIND_STYLES)]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Branches — one seaborn lineplot per branch state, units= keeps each branch its own polyline
for state, part in branch_df.groupby(BRANCH_STATE):
    sns.lineplot(
        data=part,
        x=LAYOUT_X,
        y=LAYOUT_Y,
        units=SEGMENT,
        estimator=None,
        sort=False,
        ax=ax,
        legend=False,
        **BRANCH_STYLE[state],
    )

# Nodes — active at full opacity, pruned faded
for is_pruned, part in node_df.groupby(PRUNED):
    sns.scatterplot(
        data=part,
        x=LAYOUT_X,
        y=LAYOUT_Y,
        hue=CATEGORY,
        style=CATEGORY,
        markers=marker_map,
        palette=color_map,
        s=1300,
        edgecolor=PAGE_BG,
        linewidth=1.5,
        alpha=PRUNED_ALPHA if is_pruned else 1.0,
        ax=ax,
        legend=False,
        zorder=3,
    )

# EMV inside active nodes, above pruned nodes; payoff beside each terminal
for node in tree:
    nx, ny = node[LAYOUT_X], node[LAYOUT_Y]
    if node[NODE_ID] in parent_ids:
        if node[PRUNED]:
            ax.text(
                nx,
                ny + 0.65,
                f"EMV ${node[EMV]:.0f}K",
                fontsize=8,
                fontweight="bold",
                ha="center",
                va="bottom",
                color=color_map[str(node[NODE_TYPE]).capitalize()],
                alpha=PRUNED_TEXT_ALPHA,
                zorder=4,
            )
        else:
            ax.text(
                nx,
                ny,
                f"EMV\n${node[EMV]:.0f}K",
                fontsize=8,
                fontweight="bold",
                ha="center",
                va="center",
                color=NODE_TEXT,
                zorder=4,
            )
    else:
        sign = "+" if node[PAYOFF] >= 0 else ""
        ax.text(
            nx + 0.85,
            ny,
            f"${sign}{node[PAYOFF]:.0f}K",
            fontsize=10,
            fontweight="bold",
            ha="left",
            va="center",
            color=TERMINAL_POS if node[PAYOFF] >= 0 else TERMINAL_NEG,
            alpha=PRUNED_TEXT_ALPHA if node[PRUNED] else 1.0,
            zorder=4,
        )

# Branch labels
for node in tree:
    if node[PARENT_ID] not in node_map:
        continue
    parent = node_map[node[PARENT_ID]]
    px, py = parent[LAYOUT_X], parent[LAYOUT_Y]
    nx, ny = node[LAYOUT_X], node[LAYOUT_Y]
    mid_x = px + (nx - px) * 0.45

    if pd.notna(node[PROBABILITY]):
        # Chance branch: label sits above the horizontal run, clear of the line
        label_text = f"{node[BRANCH_LABEL]}\n(p={node[PROBABILITY]:.1f})"
        # right-aligned just before the child marker; below the run when the branch descends
        label_x = nx - 1.0 if node[NODE_ID] in parent_ids else nx - 1.1
        label_y, label_va = (ny + 0.2, "bottom") if ny >= py else (ny - 0.2, "top")
    else:
        # Decision branch: label on the diagonal from the parent
        label_text = node[BRANCH_LABEL]
        label_x, label_y, label_va = px + (mid_x - px) * 0.65, py + (ny - py) * 0.65, "center"
    ax.text(
        label_x,
        label_y,
        label_text,
        fontsize=8,
        fontweight="bold",
        ha="right" if pd.notna(node[PROBABILITY]) else "center",
        va=label_va,
        color=INK,
        alpha=PRUNED_TEXT_ALPHA if node[PRUNED] else 1.0,
        zorder=4,
        bbox={"boxstyle": "round,pad=0.2", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.95},
    )

# Cross marks on every pruned branch, at the elbow where the branch becomes horizontal
mark_df = pd.DataFrame(
    [
        {
            LAYOUT_X: node_map[n[PARENT_ID]][LAYOUT_X] + (n[LAYOUT_X] - node_map[n[PARENT_ID]][LAYOUT_X]) * 0.45,
            LAYOUT_Y: n[LAYOUT_Y],
        }
        for n in tree
        if n[PRUNED] and n[PARENT_ID] in node_map
    ],
    columns=[LAYOUT_X, LAYOUT_Y],
)
sns.scatterplot(
    data=mark_df,
    x=LAYOUT_X,
    y=LAYOUT_Y,
    marker="X",
    color=PRUNE_COLOR,
    s=170,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
    zorder=5,
)

# Legend
legend_elements = [
    Line2D(
        [0],
        [0],
        marker=marker_map[cat],
        color="none",
        markerfacecolor=color_map[cat],
        markeredgecolor=PAGE_BG,
        markersize=12,
        label=cat if "Payoff" in cat else f"{cat} Node",
    )
    for cat in color_map
]
legend_elements.append(
    Line2D(
        [0],
        [0],
        marker="X",
        color="none",
        markerfacecolor=PRUNE_COLOR,
        markeredgecolor=PAGE_BG,
        markersize=10,
        label="Pruned (crossed)",
    )
)
legend_elements.append(Line2D([0], [0], color=INK_MUTED, linestyle="--", linewidth=2, alpha=0.7, label="Pruned Branch"))
ax.legend(
    handles=legend_elements,
    loc="upper left",
    fontsize=8,
    framealpha=0.9,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    fancybox=False,
)

title = "tree-decision · python · seaborn · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", pad=12, color=INK)
x_span = df[LAYOUT_X].max() - df[LAYOUT_X].min()
y_span = df[LAYOUT_Y].max() - df[LAYOUT_Y].min()
ax.set_xlim(df[LAYOUT_X].min() - 0.05 * x_span, df[LAYOUT_X].max() + 0.14 * x_span)
ax.set_ylim(df[LAYOUT_Y].min() - 0.12 * y_span, df[LAYOUT_Y].max() + 0.14 * y_span)
ax.axis("off")

# Save — no bbox_inches="tight" (seaborn canvas rule: figsize × dpi must land exactly)
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
