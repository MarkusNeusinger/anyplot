""" anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 79/100 | Updated: 2026-11-30
"""

import sys


# Prevent matplotlib.py from shadowing the matplotlib package on sys.path
sys.path = [p for p in sys.path if not p.endswith("/python")]

import os

import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — node type colors (semantic mapping)
DECISION_COLOR = "#4467A3"  # blue (position 3) — decision / control
CHANCE_COLOR = "#BD8233"  # ochre (position 4) — uncertainty / risk
TERMINAL_COLOR = "#009E73"  # brand green (position 1) — outcome / payoff
PRUNED_COLOR = INK_MUTED
PRUNED_MARK = "#AE3030"  # Imprint matte red — rejection / loss semantic

# Constants
DECISION, CHANCE, TERMINAL = "decision", "chance", "terminal"  # node kinds of a decision tree

# Columns: set these to your table's column names
NODE_ID = "Node"  # role: node_id
NODE_TYPE = "Node type"  # role: node_type
PARENT_ID = "Parent"  # role: parent_id
BRANCH_LABEL = "Branch label"  # role: branch_label
PROBABILITY = "Probability"  # role: probability
PAYOFF = "Payoff (USD)"  # role: payoff
EMV = "EMV (USD)"  # role: extra
PRUNED = "Pruned"  # role: extra
LAYOUT_X = "Layout x"  # role: extra
LAYOUT_Y = "Layout y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("tree.csv")
# Two-stage investment decision tree, one row per node.
# EMV rollback: D2=max(1.2M,800K)=1.2M, C1=0.6×1.2M+0.4×100K=760K, D1=max(760K,0)=760K
df = pd.DataFrame(
    {
        NODE_ID: ["D1", "C1", "T1", "D2", "T2", "T3", "T4"],
        NODE_TYPE: ["decision", "chance", "terminal", "decision", "terminal", "terminal", "terminal"],
        PARENT_ID: [None, "D1", "D1", "C1", "C1", "D2", "D2"],
        BRANCH_LABEL: [None, "Invest", "Don't Invest", "High Demand (0.6)", "Low Demand (0.4)", "Expand", "Maintain"],
        PROBABILITY: [None, None, None, 0.6, 0.4, None, None],
        PAYOFF: [None, None, 0, None, 100000, 1200000, 800000],
        EMV: [760000, 760000, None, 1200000, None, None, None],
        PRUNED: [False, False, True, False, False, False, True],
        # Tree layout (not data): coordinate space tuned to 18×10 ≈ 16:9
        LAYOUT_X: [2.0, 6.0, 6.0, 10.5, 10.5, 15.2, 15.2],
        LAYOUT_Y: [5.0, 7.0, 2.8, 8.4, 5.0, 9.4, 7.4],
    }
)

# Plot: reads only df and the constants above
positions = {
    row[NODE_ID]: (row[LAYOUT_X], row[LAYOUT_Y])
    for _, row in df.dropna(subset=[NODE_ID, LAYOUT_X, LAYOUT_Y]).iterrows()
}
nodes = [
    tuple(None if pd.isna(v) else v for v in (r[NODE_ID], r[NODE_TYPE], r[PARENT_ID], r[BRANCH_LABEL]))
    + tuple(None if pd.isna(v) else v for v in (r[PROBABILITY], r[PAYOFF], r[EMV]))
    + (bool(r[PRUNED]) if pd.notna(r[PRUNED]) else False,)
    for _, r in df.iterrows()
]

# Canvas — 3200×1800 px (landscape 16:9). No bbox_inches="tight".
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Draw branches first (under nodes)
for node in nodes:
    nid, ntype, parent_id, label, prob, payoff, emv, pruned = node
    if nid not in positions or parent_id not in positions:
        continue
    px, py = positions[parent_id]
    cx, cy = positions[nid]

    line_color = PRUNED_COLOR if pruned else INK_SOFT
    lw = 1.4 if pruned else 2.0
    ls = "dashed" if pruned else "solid"

    arrow = FancyArrowPatch(
        (px, py),
        (cx, cy),
        arrowstyle="-",
        color=line_color,
        linestyle=ls,
        linewidth=lw,
        zorder=1,
        connectionstyle="arc3,rad=0.0",
    )
    ax.add_patch(arrow)

    # Pruned × marker at midpoint
    if pruned:
        mx, my = (px + cx) / 2, (py + cy) / 2
        ax.plot(mx, my, marker="x", markersize=12, color=PRUNED_MARK, markeredgewidth=2.5, zorder=5)

    # Branch label — 30% along the branch, offset toward open space
    if label:
        t = 0.30
        lx = px + (cx - px) * t
        ly = py + (cy - py) * t
        off = 0.55 if cy >= py else -0.55
        ax.text(
            lx,
            ly + off,
            label,
            fontsize=7,
            ha="center",
            va="center",
            color=PRUNED_COLOR if pruned else INK_SOFT,
            bbox={
                "boxstyle": "round,pad=0.2",
                "facecolor": ELEVATED_BG,
                "edgecolor": INK_MUTED,
                "alpha": 0.92,
                "linewidth": 0.6,
            },
            zorder=6,
        )

# Draw nodes
NODE_R = 0.58  # radius / half-size — large enough for two-line EMV text
SHADOW = [pe.SimplePatchShadow(offset=(3, -3), shadow_rgbFace="black", alpha=0.13), pe.Normal()]

for node in nodes:
    nid, ntype, parent_id, label, prob, payoff, emv, pruned = node
    if nid not in positions:
        continue
    x, y = positions[nid]

    if ntype == DECISION:
        rect = FancyBboxPatch(
            (x - NODE_R, y - NODE_R),
            NODE_R * 2,
            NODE_R * 2,
            boxstyle="round,pad=0.03",
            facecolor=DECISION_COLOR,
            edgecolor=PAGE_BG,
            linewidth=1.8,
            zorder=3,
        )
        rect.set_path_effects(SHADOW)
        ax.add_patch(rect)
        if emv is not None:
            emv_str = f"${emv / 1e6:.1f}M" if emv >= 1e6 else f"${emv / 1e3:.0f}K"
            ax.text(
                x,
                y + 0.08,
                "EMV",
                fontsize=7,
                ha="center",
                va="bottom",
                color="white",
                fontweight="bold",
                zorder=4,
                alpha=0.85,
            )
            ax.text(
                x, y - 0.08, emv_str, fontsize=8.5, ha="center", va="top", color="white", fontweight="bold", zorder=4
            )

    elif ntype == CHANCE:
        circle = plt.Circle((x, y), NODE_R, facecolor=CHANCE_COLOR, edgecolor=PAGE_BG, linewidth=1.8, zorder=3)
        circle.set_path_effects(SHADOW)
        ax.add_patch(circle)
        if emv is not None:
            emv_str = f"${emv / 1e6:.1f}M" if emv >= 1e6 else f"${emv / 1e3:.0f}K"
            ax.text(
                x,
                y + 0.08,
                "EMV",
                fontsize=7,
                ha="center",
                va="bottom",
                color="white",
                fontweight="bold",
                zorder=4,
                alpha=0.85,
            )
            ax.text(
                x, y - 0.08, emv_str, fontsize=8.5, ha="center", va="top", color="white", fontweight="bold", zorder=4
            )

    elif ntype == TERMINAL:
        tri_color = TERMINAL_COLOR if not pruned else PRUNED_COLOR
        r = NODE_R * 0.88
        triangle = plt.Polygon(
            [(x - r * 0.55, y - r), (x - r * 0.55, y + r), (x + r, y)],
            facecolor=tri_color,
            edgecolor=PAGE_BG,
            linewidth=1.8,
            zorder=3,
        )
        triangle.set_path_effects(SHADOW)
        ax.add_patch(triangle)
        if payoff is not None:
            pay_str = f"${payoff / 1e6:.1f}M" if payoff >= 1e6 else f"${payoff / 1e3:.0f}K"
            ax.text(
                x + r + 0.25,
                y,
                pay_str,
                fontsize=9,
                ha="left",
                va="center",
                fontweight="bold",
                color=tri_color,
                zorder=4,
            )

# Legend
legend_handles = [
    mpatches.Patch(facecolor=DECISION_COLOR, edgecolor=PAGE_BG, label="Decision Node"),
    mpatches.Patch(facecolor=CHANCE_COLOR, edgecolor=PAGE_BG, label="Chance Node"),
    mpatches.Patch(facecolor=TERMINAL_COLOR, edgecolor=PAGE_BG, label="Terminal Node"),
    plt.Line2D(
        [0],
        [0],
        color=PRUNED_MARK,
        marker="x",
        linestyle="--",
        markeredgewidth=2.0,
        markersize=9,
        label="Pruned Branch",
        linewidth=1.2,
    ),
]
leg = ax.legend(
    handles=legend_handles,
    fontsize=7.5,
    loc="lower right",
    framealpha=0.95,
    edgecolor=INK_MUTED,
    fancybox=True,
    borderpad=0.8,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Title — 48 chars; within 67-char baseline so default fontsize 12 is fine
title = "tree-decision · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", pad=10, color=INK)

ax.set_xlim(0.5, 17.8)
ax.set_ylim(1.2, 10.5)
ax.set_aspect("equal")
ax.axis("off")

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
