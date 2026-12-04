"""anyplot.ai
bubble-packed: Basic Packed Bubble Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.collections as mcoll
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_RADIUS = 2.0  # radius of the largest circle in layout units; every other radius follows from its value
FIT = 0.9  # a label block must sit inside this share of its circle's radius

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: label
BUDGET = "Budget (thousand USD)"  # role: value
DIVISION = "Division"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("budgets.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Engineering",
            "Marketing",
            "Sales",
            "Operations",
            "HR",
            "Finance",
            "R&D",
            "Customer Support",
            "Legal",
            "IT",
            "Design",
            "Product",
            "Data Science",
            "Security",
            "QA",
        ],
        BUDGET: [950, 420, 680, 310, 160, 280, 820, 200, 130, 370, 230, 580, 470, 145, 175],
        DIVISION: [
            "Engineering",
            "Business",
            "Business",
            "Operations",
            "Operations",
            "Operations",
            "Engineering",
            "Operations",
            "Compliance",
            "Engineering",
            "Business",
            "Business",
            "Engineering",
            "Compliance",
            "Compliance",
        ],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(BUDGET, ascending=False, ignore_index=True)
n = len(df)
divisions = list(df[DIVISION].unique())
group_ids = df[DIVISION].map({g: i for i, g in enumerate(divisions)}).to_numpy()
color_of = {g: IMPRINT_PALETTE[i] for i, g in enumerate(divisions)}
colors = [color_of[g] for g in df[DIVISION]]

# Area proportional to value: radius grows with the square root of the value
radii = MAX_RADIUS * np.sqrt(df[BUDGET].to_numpy(dtype=float) / df[BUDGET].max())

# Deterministic start: every division begins around its own anchor on a ring
anchor_angles = 2 * np.pi * np.arange(len(divisions)) / len(divisions) + np.pi / 4
anchors = 2.6 * np.column_stack([np.cos(anchor_angles), np.sin(anchor_angles)])
seed_angles = np.arange(n) * 2.399963  # golden angle spreads members around the anchor
positions = anchors[group_ids] + 0.9 * np.sqrt(np.arange(n) + 1)[:, None] * np.column_stack(
    [np.cos(seed_angles), np.sin(seed_angles)]
)

# Force simulation: pull to the centre, pull to the division centroid, push overlaps apart
for iteration in range(700):
    cooling = 1 - 0.7 * iteration / 700
    centroids = np.array([positions[group_ids == g].mean(axis=0) for g in range(len(divisions))])
    positions -= 0.05 * cooling * positions / np.maximum(np.linalg.norm(positions, axis=1, keepdims=True), 0.05)
    to_group = centroids[group_ids] - positions
    positions += 0.08 * cooling * to_group / np.maximum(np.linalg.norm(to_group, axis=1, keepdims=True), 0.05)
    for i in range(n):
        for j in range(i + 1, n):
            delta = positions[j] - positions[i]
            dist = np.linalg.norm(delta)
            gap = 0.05 if group_ids[i] == group_ids[j] else 0.30
            min_dist = radii[i] + radii[j] + gap
            if 0.001 < dist < min_dist:
                shift = (min_dist - dist) / 2 * delta / dist
                positions[i] -= shift
                positions[j] += shift

# Settle: separation only, so no circle crosses another
for _ in range(200):
    for i in range(n):
        for j in range(i + 1, n):
            delta = positions[j] - positions[i]
            dist = np.linalg.norm(delta)
            min_dist = radii[i] + radii[j] + 0.04
            if 0.001 < dist < min_dist:
                shift = (min_dist - dist) / 2 * delta / dist
                positions[i] -= shift
                positions[j] += shift

# Centre the cluster on its bounding box
low = (positions - radii[:, None]).min(axis=0)
high = (positions + radii[:, None]).max(axis=0)
positions -= (low + high) / 2
half_extent = (high - low).max() / 2 + 0.35

# Canvas: square, axes fill the page below the title
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.92, bottom=0.02)
ax.set_xlim(-half_extent, half_extent)
ax.set_ylim(-half_extent, half_extent)
ax.set_aspect("equal")
ax.axis("off")
ax.apply_aspect()
renderer = fig.canvas.get_renderer()
px_per_unit = ax.get_window_extent().width / (2 * half_extent)

circles = [mpatches.Circle(positions[i], radii[i]) for i in range(n)]
ax.add_collection(
    mcoll.PatchCollection(circles, facecolors=colors, edgecolors=PAGE_BG, linewidths=2.0, alpha=0.92, zorder=2)
)

# Labels: the largest font whose name + value block fits inside the circle; otherwise outside
outside = []
for i in range(n):
    name, value_text = df[DEPARTMENT][i], f"${df[BUDGET][i]:,.0f}K"
    rgb = [int(colors[i][k : k + 2], 16) / 255 for k in (1, 3, 5)]
    text_color = "#1A1A17" if 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2] > 0.35 else "#F0EFE8"
    placed = False
    for fontsize in range(12, 9, -1):
        for display in (name, name.replace(" ", "\n")):
            probe_name = ax.text(0, 0, display, fontsize=fontsize, fontweight="bold")
            probe_value = ax.text(0, 0, value_text, fontsize=fontsize - 2)
            name_box = probe_name.get_window_extent(renderer)
            value_box = probe_value.get_window_extent(renderer)
            probe_name.remove()
            probe_value.remove()
            half_w = max(name_box.width, value_box.width) / 2
            half_h = (name_box.height + value_box.height + 4) / 2
            if np.hypot(half_w, half_h) <= FIT * radii[i] * px_per_unit:
                ax.annotate(
                    display,
                    positions[i],
                    xytext=(0, 1.5),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=fontsize,
                    fontweight="bold",
                    color=text_color,
                    zorder=3,
                )
                ax.annotate(
                    value_text,
                    positions[i],
                    xytext=(0, -1.5),
                    textcoords="offset points",
                    ha="center",
                    va="top",
                    fontsize=fontsize - 2,
                    color=text_color,
                    zorder=3,
                )
                placed = True
                break
        if placed:
            break
    if not placed:
        outside.append(i)

# Outside labels for circles too small to hold their text: nearest free spot with a clear leader
placed_boxes = []
for i in outside:
    cx, cy = positions[i]
    text = f"{df[DEPARTMENT][i]}\n${df[BUDGET][i]:,.0f}K"
    probe = ax.text(0, 0, text, fontsize=9, fontweight="bold")
    box = probe.get_window_extent(renderer)
    probe.remove()
    half_w, half_h = box.width / 2 / px_per_unit, box.height / 2 / px_per_unit
    best = None
    for distance in np.arange(radii[i] + 0.7, radii[i] + 4.0, 0.2):
        for angle in np.linspace(0, 2 * np.pi, 48, endpoint=False):
            lx, ly = cx + distance * np.cos(angle), cy + distance * np.sin(angle)
            if abs(lx) + half_w > half_extent or abs(ly) + half_h > half_extent:
                continue
            # nearest point of the label box to every circle must stay outside that circle
            near_x = np.clip(positions[:, 0], lx - half_w - 0.08, lx + half_w + 0.08)
            near_y = np.clip(positions[:, 1], ly - half_h - 0.08, ly + half_h + 0.08)
            if np.any(np.hypot(near_x - positions[:, 0], near_y - positions[:, 1]) < radii):
                continue
            if any(abs(lx - bx) < half_w + bw and abs(ly - by) < half_h + bh for bx, by, bw, bh in placed_boxes):
                continue
            # the leader from the circle edge to the box edge must not cross another circle
            end_x, end_y = np.clip(cx, lx - half_w, lx + half_w), np.clip(cy, ly - half_h, ly + half_h)
            samples = np.linspace(0, 1, 25)
            sx, sy = cx + (end_x - cx) * samples, cy + (end_y - cy) * samples
            crossing = np.hypot(sx[:, None] - positions[:, 0], sy[:, None] - positions[:, 1]) < radii - 0.02
            crossing[:, i] = False
            if crossing.any():
                continue
            best = (lx, ly, end_x, end_y, half_w, half_h)
            break
        if best:
            break
    if best is None:
        continue
    lx, ly, end_x, end_y, half_w, half_h = best
    placed_boxes.append((lx, ly, half_w + 0.1, half_h + 0.1))
    ax.annotate(
        text,
        xy=(
            cx + radii[i] * (end_x - cx) / np.hypot(end_x - cx, end_y - cy),
            cy + radii[i] * (end_y - cy) / np.hypot(end_x - cx, end_y - cy),
        ),
        xytext=(lx, ly),
        fontsize=9,
        fontweight="bold",
        color=INK,
        ha="center",
        va="center",
        arrowprops={"arrowstyle": "-", "color": INK_MUTED, "lw": 1.0, "shrinkA": 0, "shrinkB": 0},
        zorder=4,
    )

# Title
title = "bubble-packed · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=8)

# Legend for the divisions
legend_handles = [
    mpatches.Patch(facecolor=color_of[g], edgecolor=PAGE_BG, linewidth=1.5, label=g, alpha=0.92) for g in divisions
]
leg = ax.legend(
    handles=legend_handles,
    title=DIVISION,
    loc="lower right",
    fontsize=9,
    title_fontsize=9,
    fancybox=False,
    borderpad=0.8,
    handlelength=1.5,
    handleheight=1.2,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
