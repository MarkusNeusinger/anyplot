"""anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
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

DECISION_COLOR = IMPRINT_PALETTE[0]  # #009E73 brand green — first series / decision nodes
CHANCE_COLOR = IMPRINT_PALETTE[1]  # #C475FD lavender — chance nodes
TERMINAL_POS = IMPRINT_PALETTE[2]  # #4467A3 blue — positive payoff terminals
TERMINAL_NEG = IMPRINT_PALETTE[4]  # #AE3030 matte red — semantic anchor for loss/negative
PRUNE_COLOR = IMPRINT_PALETTE[4]  # #AE3030 for X marks on pruned branches

PRUNED_ALPHA = 0.30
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
BRANCH_LW = {"optimal": 2.5, "pruned": 1.8}
BRANCH_DASH = {"optimal": (1, 0), "pruned": (4, 2)}
BRANCH_COLOR = {"optimal": INK_SOFT, "pruned": INK_MUTED}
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
# Two-stage R&D investment decision (go / no-go); payoffs and EMV in $K
df = pd.DataFrame(
    [
        ("D1", "decision", None, "", None, None, 130, False, 1.5, 3.0),
        ("C1", "chance", "D1", "Invest", None, None, 130, False, 6.0, 4.8),
        ("C2", "chance", "D1", "Partner", None, None, 80, True, 6.0, 1.2),
        ("T1", "terminal", "C1", "High Demand", 0.6, 300, None, False, 11.5, 5.8),
        ("T2", "terminal", "C1", "Low Demand", 0.4, -125, None, False, 11.5, 3.8),
        ("T3", "terminal", "C2", "High Demand", 0.6, 150, None, True, 11.5, 2.0),
        ("T4", "terminal", "C2", "Low Demand", 0.4, -25, None, True, 11.5, 0.4),
    ],
    columns=[NODE_ID, NODE_TYPE, PARENT_ID, BRANCH_LABEL, PROBABILITY, PAYOFF, EMV, PRUNED, LAYOUT_X, LAYOUT_Y],
)

# Plot
df[PRUNED] = df[PRUNED].fillna(False).astype(bool)
tree = df.to_dict("records")
node_map = {n[NODE_ID]: n for n in tree}

# Branch table — sns.lineplot with units draws one polyline per segment (idiomatic seaborn)
SEG, STYLE, LW = "seg", "style", "lw"
branch_rows = []
for node in tree:
    if node[PARENT_ID] not in node_map:
        continue
    parent = node_map[node[PARENT_ID]]
    px, py = parent[LAYOUT_X], parent[LAYOUT_Y]
    nx, ny = node[LAYOUT_X], node[LAYOUT_Y]
    mid_x = px + (nx - px) * 0.45
    seg_id = f"{parent[NODE_ID]}-{node[NODE_ID]}"
    style = STATE_NAME[node[PRUNED]]
    branch_rows.append({SEG: seg_id, LAYOUT_X: px, LAYOUT_Y: py, STYLE: style})
    branch_rows.append({SEG: seg_id, LAYOUT_X: mid_x, LAYOUT_Y: ny, STYLE: style})
    branch_rows.append({SEG: seg_id, LAYOUT_X: nx, LAYOUT_Y: ny, STYLE: style})

branch_df = pd.DataFrame(branch_rows)
# seaborn size aesthetic maps to linewidth — encodes branch importance in single call
branch_df[LW] = branch_df[STYLE].map(BRANCH_LW)

# Node table — sns.scatterplot with hue/style gives categorical shape + color encoding
CATEGORY = "category"
node_rows = []
parent_ids = set(df[PARENT_ID].dropna())
for node in tree:
    if node[NODE_ID] in parent_ids:
        category = str(node[NODE_TYPE]).capitalize()
    else:
        category = "Negative Payoff" if node[PAYOFF] < 0 else "Positive Payoff"
    node_rows.append({LAYOUT_X: node[LAYOUT_X], LAYOUT_Y: node[LAYOUT_Y], CATEGORY: category, PRUNED: node[PRUNED]})

node_df = pd.DataFrame(node_rows)

kind_categories = [str(k).capitalize() for k in df.loc[df[NODE_ID].isin(parent_ids), NODE_TYPE].unique()]
marker_map = {"Positive Payoff": ">", "Negative Payoff": ">"}  # right-pointing triangles — terminals
color_map = {"Positive Payoff": TERMINAL_POS, "Negative Payoff": TERMINAL_NEG}
for i, kind in enumerate(kind_categories):
    color_map[kind], marker_map[kind] = KIND_STYLES[i % len(KIND_STYLES)]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Branches — single seaborn call with hue+style+size+units (all four seaborn aesthetics)
# Combines branch type, line style, and line weight encoding in one idiomatic call
n_lines_before = len(ax.lines)
sns.lineplot(
    data=branch_df,
    x=LAYOUT_X,
    y=LAYOUT_Y,
    hue=STYLE,
    style=STYLE,
    size=LW,
    dashes=BRANCH_DASH,
    palette=BRANCH_COLOR,
    sizes=(1.8, 2.5),
    units=SEG,
    estimator=None,
    sort=False,
    ax=ax,
    legend=False,
)
# Dim pruned lines — hue draws "optimal" before "pruned" (alphabetical), so pruned lines are last
n_optimal_segs = branch_df[branch_df[STYLE] == "optimal"][SEG].nunique()
for line in ax.lines[n_lines_before + n_optimal_segs :]:
    line.set_alpha(0.65)

# Nodes — active at full opacity, pruned faded
active_nodes = node_df[~node_df[PRUNED]]
pruned_nodes = node_df[node_df[PRUNED]]

sns.scatterplot(
    data=active_nodes,
    x=LAYOUT_X,
    y=LAYOUT_Y,
    hue=CATEGORY,
    style=CATEGORY,
    markers=marker_map,
    palette=color_map,
    s=1800,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    ax=ax,
    legend=False,
    zorder=3,
)
sns.scatterplot(
    data=pruned_nodes,
    x=LAYOUT_X,
    y=LAYOUT_Y,
    hue=CATEGORY,
    style=CATEGORY,
    markers=marker_map,
    palette=color_map,
    s=1800,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    alpha=PRUNED_ALPHA,
    ax=ax,
    legend=False,
    zorder=3,
)

# EMV labels inside active nodes; above pruned nodes
for node in tree:
    nx, ny = node[LAYOUT_X], node[LAYOUT_Y]
    al = PRUNED_ALPHA if node[PRUNED] else 1.0

    if node[NODE_ID] in parent_ids:
        node_color = color_map[str(node[NODE_TYPE]).capitalize()]
        if node[PRUNED]:
            ax.text(
                nx,
                ny + 0.58,
                f"EMV ${node[EMV]:.0f}K",
                fontsize=8,
                fontweight="bold",
                ha="center",
                va="bottom",
                color=node_color,
                alpha=max(al, 0.55),
                zorder=4,
            )
        else:
            ax.text(
                nx,
                ny,
                f"EMV\n${node[EMV]:.0f}K",
                fontsize=9,
                fontweight="bold",
                ha="center",
                va="center",
                color=NODE_TEXT,
                zorder=4,
            )
    else:
        tc = TERMINAL_POS if node[PAYOFF] >= 0 else TERMINAL_NEG
        sign = "+" if node[PAYOFF] >= 0 else ""
        ax.text(
            nx + 0.55,
            ny,
            f"${sign}{node[PAYOFF]:.0f}K",
            fontsize=10,
            fontweight="bold",
            ha="left",
            va="center",
            color=tc,
            alpha=al,
            zorder=4,
        )

# Branch labels + pruned X marks
for node in tree:
    if node[PARENT_ID] not in node_map:
        continue
    parent = node_map[node[PARENT_ID]]
    px, py = parent[LAYOUT_X], parent[LAYOUT_Y]
    nx, ny = node[LAYOUT_X], node[LAYOUT_Y]
    al = PRUNED_ALPHA if node[PRUNED] else 1.0
    mid_x = px + (nx - px) * 0.45

    label_text = node[BRANCH_LABEL]
    if pd.notna(node[PROBABILITY]):
        label_text = f"{node[BRANCH_LABEL]}\n(p={node[PROBABILITY]:.1f})"
        # Place on horizontal segment past the elbow — avoids overlapping parent chance node
        label_x = mid_x + (nx - mid_x) * 0.4
        label_y = ny + (0.28 if ny >= py else -0.28)
    else:
        label_x = (px + mid_x) / 2 + 0.1
        label_y = (py + ny) / 2
    ax.text(
        label_x,
        label_y,
        label_text,
        fontsize=9,
        fontweight="bold",
        ha="center",
        va="center",
        color=INK,
        alpha=max(al, 0.5),
        zorder=4,
        bbox={"boxstyle": "round,pad=0.2", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.95},
    )

    # Double-strike X mark for pruned branches
    if node[PRUNED]:
        mark_x = mid_x - 0.1
        mark_y = ny
        ax.plot(
            [mark_x - 0.10, mark_x + 0.10],
            [mark_y - 0.16, mark_y + 0.16],
            color=PRUNE_COLOR,
            linewidth=2.2,
            alpha=0.85,
            zorder=5,
        )
        ax.plot(
            [mark_x - 0.10, mark_x + 0.10],
            [mark_y + 0.16, mark_y - 0.16],
            color=PRUNE_COLOR,
            linewidth=2.2,
            alpha=0.85,
            zorder=5,
        )

# Style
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
legend_elements.append(Line2D([0], [0], color=INK_MUTED, linestyle="--", linewidth=2, alpha=0.7, label="Pruned Branch"))
ax.legend(
    handles=legend_elements,
    loc="lower left",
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
ax.set_xlim(df[LAYOUT_X].min() - 0.2 * x_span, df[LAYOUT_X].max() + 0.3 * x_span)
ax.set_ylim(df[LAYOUT_Y].min() - 0.148 * y_span, df[LAYOUT_Y].max() + 0.185 * y_span)
ax.axis("off")

# Save — no bbox_inches="tight" (seaborn canvas rule: figsize × dpi must land exactly)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
