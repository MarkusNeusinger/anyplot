"""anyplot.ai
fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Created: 2026-12-22
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category bone in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants: the effect at the head and the layout of the diagram (inches on the canvas)
PROBLEM = "Checkout errors after the Friday release"
LEAN = 0.45  # horizontal run of a bone per unit of its height, leaning away from the head
RIB_LEN = 0.42  # length of a cause rib
CAUSE_PT = 8  # font size of cause labels
SUB_PT = 8  # font size of sub-cause labels
WRAP = 15  # characters per label line

# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
CAUSE = "Cause"  # role: cause
SUB_CAUSE = "Sub-cause"  # role: sub_cause

# Data: replace this block with your own table, for example df = pd.read_csv("incident_causes.csv")
rows = [
    ("People", "On-call handover gap", "No shared runbook"),
    ("People", "Reviewer new to module", None),
    ("People", "Release-day fatigue", None),
    ("Process", "Change freeze skipped", "Deadline pressure"),
    ("Process", "Rollback never tested", None),
    ("Process", "Canary stage too short", None),
    ("Code", "Null cart ID unhandled", "Missing unit test"),
    ("Code", "Retry storm on timeout", None),
    ("Code", "Feature flag inverted", None),
    ("Infrastructure", "DB pool exhausted", "Pool size not scaled"),
    ("Infrastructure", "Cache node evicted", None),
    ("Monitoring", "Alert threshold too high", None),
    ("Monitoring", "Error logs sampled", "Cost-saving config"),
    ("Monitoring", "No checkout SLO", None),
    ("Third parties", "Payment API rate limit", None),
    ("Third parties", "CDN rule changed", "Vendor notice missed"),
    ("Third parties", "DNS TTL too long", None),
]
df = pd.DataFrame(rows, columns=[CATEGORY, CAUSE, SUB_CAUSE])

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.02, top=0.9)
ax_w = ax.get_position().width * fig.get_figwidth()
ax_h = ax.get_position().height * fig.get_figheight()

causes = df.dropna(subset=[CATEGORY, CAUSE])
categories = list(dict.fromkeys(causes[CATEGORY]))
colors = {cat: IMPRINT_PALETTE[i] for i, cat in enumerate(categories)}
tree = {
    cat: [(cause, list(group[SUB_CAUSE].dropna())) for cause, group in part.groupby(CAUSE, sort=False)]
    for cat, part in causes.groupby(CATEGORY, sort=False)
}
slots = {cat: sum(1 + len(subs) for _, subs in items) for cat, items in tree.items()}

# Vertical budget: each cause and each sub-cause takes one row; every bone has the
# same length, so a bone with fewer rows spreads them wider and all category names
# sit on the outer row, clear of every cause label
cat_label_room = 0.32
bone_start = 0.22
slot_h = min(0.36, (ax_h / 2 - cat_label_room - bone_start) / max(slots.values()))
bone_height = bone_start + max(slots.values()) * slot_h
steps = {cat: (bone_height - bone_start) / slots[cat] for cat in categories}

# Horizontal budget: the head box on the right, the widest label room on the left
head_lines = textwrap.wrap(PROBLEM, 18)
head_w = max(len(line) for line in head_lines) * 0.62 * 10 / 72 + 0.3
head_x = ax_w - head_w / 2 - 0.08
spine_end = ax_w - head_w - 0.08
label_lines = [
    line for t in list(causes[CAUSE]) + list(causes[SUB_CAUSE].dropna()) for line in textwrap.wrap(str(t), WRAP)
]
label_w = max(len(line) for line in label_lines) * 0.56 * CAUSE_PT / 72
left_reserve = LEAN * bone_height + RIB_LEN + label_w + 0.15
n_pairs = int(np.ceil(len(categories) / 2))
spacing = (spine_end - left_reserve) / (n_pairs - 1 + 0.45)
anchors = [spine_end - spacing * (i // 2 + 0.45) for i in range(len(categories))]

# Geometry: one segment per bone, rib and sub-cause branch, with its label position
segments, labels = [], []
for i, cat in enumerate(categories):
    side = 1 if i % 2 == 0 else -1
    x0, step = anchors[i], steps[cat]
    segments.append((f"bone-{cat}", cat, "bone", [x0, x0 - LEAN * bone_height], [0, side * bone_height]))
    labels.append((x0 - LEAN * bone_height, side * (bone_height + 0.17), cat, "category", cat))
    row = 0
    for cause, subs in tree[cat]:
        h = bone_start + (row + 0.5) * step
        xb = x0 - LEAN * h
        segments.append((f"rib-{cat}-{cause}", cat, "rib", [xb, xb - RIB_LEN], [side * h, side * h]))
        labels.append((xb - RIB_LEN - 0.05, side * h, textwrap.fill(str(cause), WRAP), "cause", cat))
        xr = xb - RIB_LEN * 0.55
        for j, sub in enumerate(subs, start=1):
            hs = h + j * step
            xs = xr - LEAN * j * step
            segments.append((f"sub-{cat}-{cause}-{j}", cat, "sub", [xr, xs], [side * h, side * hs]))
            labels.append((xs - 0.05, side * hs, textwrap.fill(str(sub), WRAP), "sub", cat))
        row += 1 + len(subs)

seg_df = pd.DataFrame(
    [
        {"segment": seg, CATEGORY: cat, "kind": kind, "x": x, "y": y}
        for seg, cat, kind, xs, ys in segments
        for x, y in zip(xs, ys, strict=True)
    ]
)

# Problem box at the head; the spine below runs to its measured left edge
ax.set_xlim(0, ax_w)
ax.set_ylim(-ax_h / 2, ax_h / 2)
head = ax.text(
    head_x,
    0,
    "\n".join(head_lines),
    ha="center",
    va="center",
    fontsize=10,
    fontweight="bold",
    color=INK,
    linespacing=1.3,
    bbox={"boxstyle": "round,pad=0.6", "facecolor": ELEVATED_BG, "edgecolor": INK, "linewidth": 2.5},
)
fig.canvas.draw()
head_left = ax.transData.inverted().transform((head.get_bbox_patch().get_window_extent().x0, 0))[0]

# Spine leading into the head, then the category bones, ribs and sub-cause branches
spine_df = pd.DataFrame({"x": [0.08, head_left + 0.02], "y": [0, 0]})
sns.lineplot(data=spine_df, x="x", y="y", color=INK, linewidth=4.5, ax=ax)
sns.lineplot(
    data=seg_df,
    x="x",
    y="y",
    units="segment",
    estimator=None,
    sort=False,
    hue=CATEGORY,
    palette=colors,
    size="kind",
    sizes={"bone": 3.2, "rib": 1.8, "sub": 1.2},
    legend=False,
    ax=ax,
)

# Labels: category names boxed at the bone ends, causes and sub-causes left of their ribs
for x, y, text, kind, cat in labels:
    if kind == "category":
        ax.text(
            x,
            y,
            text,
            ha="center",
            va="center",
            fontsize=9,
            fontweight="bold",
            color=INK,
            bbox={"boxstyle": "round,pad=0.35", "facecolor": ELEVATED_BG, "edgecolor": colors[cat], "linewidth": 2},
        )
    elif kind == "cause":
        ax.text(x, y, text, ha="right", va="center", fontsize=CAUSE_PT, color=INK)
    else:
        ax.text(x, y, text, ha="right", va="center", fontsize=SUB_PT, style="italic", color=INK_SOFT)

# Style: positions carry no scale, so no axes, ticks or gridlines
ax.set_axis_off()
fig.suptitle("fishbone-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.965)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
