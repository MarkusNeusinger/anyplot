""" anyplot.ai
fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-22
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category bone in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the effect at the head of the spine, and the diagram's geometry in canvas units (100 × 56.25)
PROBLEM = "Checkout API outage during peak sale"
SPINE_Y = 26.5
TAIL_X = 2.5
HEAD_RIGHT = 97.5
BONE_ROOM = 21  # height from the spine to the tip of the longest bone
LEAN = 1 / np.tan(np.radians(64))  # horizontal lean per unit of bone height, away from the head

# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
CAUSE = "Cause"  # role: cause
SUB_CAUSE = "Sub-cause"  # role: sub_cause

# Data: replace this block with your own table, for example df = pd.read_csv("incident_causes.csv")
df = pd.DataFrame(
    [
        ("Infrastructure", "DB pool exhausted", "pool size never resized"),
        ("Infrastructure", "Autoscaling too slow", "cold-start images"),
        ("Infrastructure", "Cache in one zone", None),
        ("Software", "Retry storm", "no backoff jitter"),
        ("Software", "Memory leak in v2.4", None),
        ("Software", "Unbounded query", "missing index"),
        ("Software", "Flag default on", None),
        ("Process", "Deploy in freeze", "approval skipped"),
        ("Process", "Load test skipped", "staging too small"),
        ("People", "On-call fatigue", None),
        ("People", "Runbook outdated", "owner left team"),
        ("People", "Single DB expert", None),
        ("Monitoring", "No saturation alert", None),
        ("Monitoring", "Dashboards lag 5 min", None),
        ("Monitoring", "Logs sampled at 1 %", "sampling too coarse"),
        ("Vendors", "Gateway rate limit", "quota not raised"),
        ("Vendors", "DNS TTL too long", None),
    ],
    columns=[CATEGORY, CAUSE, SUB_CAUSE],
)

# Plot: reads only df and the constants above
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 100)
ax.set_ylim(0, 56.25)
ax.set_aspect("equal")
ax.axis("off")
renderer = fig.canvas.get_renderer()
to_data = ax.transData.inverted()

# Head: the problem statement in a box at the right end of the spine
head = ax.text(
    HEAD_RIGHT,
    SPINE_Y,
    textwrap.fill(PROBLEM, 15),
    ha="right",
    va="center",
    fontsize=11,
    fontweight="bold",
    color=INK,
    linespacing=1.35,
    bbox={"boxstyle": "round,pad=0.7", "facecolor": ELEVATED_BG, "edgecolor": INK, "linewidth": 2},
    zorder=4,
)
fig.draw_without_rendering()  # positions the box patch so its edge can be measured
head_left = head.get_bbox_patch().get_window_extent(renderer).transformed(to_data).x0

# Spine: one horizontal line from the tail into the head
ax.annotate(
    "",
    xy=(head_left, SPINE_Y),
    xytext=(TAIL_X, SPINE_Y),
    arrowprops={"arrowstyle": "-|>,head_length=0.8,head_width=0.4", "linewidth": 3.5, "color": INK},
    zorder=3,
)

# Bones: categories in data order, alternating above and below, in opposite pairs at even spacing
categories = df[CATEGORY].dropna().unique()
n_pairs = int(np.ceil(len(categories) / 2))
slot = (head_left - 4 - TAIL_X) / n_pairs
rib_step = BONE_ROOM / (df.groupby(CATEGORY, sort=False)[CAUSE].size().max() + 0.5)

for i, category in enumerate(categories):
    color = IMPRINT_PALETTE[i]
    side = 1 if i % 2 == 0 else -1
    joint_x = TAIL_X + (i // 2 + 1) * slot
    causes = df[df[CATEGORY] == category]
    height = rib_step * (len(causes) + 0.5)
    tip_x, tip_y = joint_x - height * LEAN, SPINE_Y + side * height
    ax.plot([joint_x, tip_x], [SPINE_Y, tip_y], color=color, linewidth=3, solid_capstyle="round", zorder=2)
    ax.text(
        tip_x,
        tip_y + side * 0.9,
        category,
        ha="center",
        va="bottom" if side > 0 else "top",
        fontsize=10,
        fontweight="bold",
        color=INK,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": ELEVATED_BG, "edgecolor": color, "linewidth": 1.8},
        zorder=4,
    )

    # Ribs: each cause as a short horizontal rib on its bone, its sub-cause hanging from the rib
    for j, (cause, sub_cause) in enumerate(zip(causes[CAUSE], causes[SUB_CAUSE], strict=True)):
        rib_y = SPINE_Y + side * rib_step * (j + 1)
        rib_x = joint_x - abs(rib_y - SPINE_Y) * LEAN
        label = ax.text(
            rib_x - 1.6,  # clear of the bone, which leans over the label on the upper side
            rib_y + 0.35,
            cause if pd.notna(cause) else "",
            ha="right",
            va="bottom",
            fontsize=8,
            color=INK,
            zorder=4,
        )
        rib_end = min(label.get_window_extent(renderer).transformed(to_data).x0, rib_x - 6) - 0.4
        ax.plot([rib_x, rib_end], [rib_y, rib_y], color=color, linewidth=1.6, zorder=2)
        if pd.notna(sub_cause) and str(sub_cause).strip():
            ax.plot([rib_x - 2.0, rib_x - 2.8], [rib_y, rib_y - 1.7], color=color, linewidth=1.2, alpha=0.9, zorder=2)
            ax.text(
                rib_x - 3.2,
                rib_y - 1.7,
                str(sub_cause),
                ha="right",
                va="center",
                fontsize=7,
                fontstyle="italic",
                color=INK_SOFT,
                zorder=4,
            )

# Style
fig.suptitle("fishbone-basic · python · matplotlib · anyplot.ai", y=0.975, fontsize=12, fontweight="medium", color=INK)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
