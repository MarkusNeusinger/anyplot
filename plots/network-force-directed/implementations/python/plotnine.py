"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_point,
    geom_segment,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_size_identity,
    theme,
    xlim,
    ylim,
)


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your edge list's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
WEIGHT = "Weight"  # role: weight
SOURCE_DEPT = "Source department"  # role: source_group
TARGET_DEPT = "Target department"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("collaborations.csv")
rng = np.random.default_rng(42)

# 40-person organization; departments differ in size and in how densely they collaborate
people = {
    "Engineering": ["Ada", "Ben", "Cleo", "Dev", "Eli", "Fay", "Gus", "Hana", "Ivo", "Jun", "Kai", "Lena"],
    "Design": ["Maya", "Noor", "Omar", "Pia", "Quin", "Rhea", "Sven", "Tara", "Uma"],
    "Marketing": ["Vik", "Wren", "Xia", "Yara", "Zane", "Abe", "Bea", "Cal", "Dina", "Eric", "Flo"],
    "Sales": ["Gia", "Hugo", "Ines", "Jax", "Kira", "Leo", "Mina", "Nils"],
}
extra_edges = {"Engineering": 9, "Design": 3, "Marketing": 6, "Sales": 2}  # beyond a spanning tree
edge_rows: list[tuple[str, str, int, str, str]] = []
seen: set[frozenset[str]] = set()
degree_count = {name: 0 for names in people.values() for name in names}


def add_edge(src: str, tgt: str, weight: int, src_dept: str, tgt_dept: str) -> bool:
    pair = frozenset((src, tgt))
    if src == tgt or pair in seen:
        return False
    seen.add(pair)
    degree_count[src] += 1
    degree_count[tgt] += 1
    edge_rows.append((src, tgt, weight, src_dept, tgt_dept))
    return True


for dept, names in people.items():
    # Preferential attachment: each newcomer links to an existing member, favouring well-connected ones
    for i in range(1, len(names)):
        w = np.array([degree_count[m] + 1.0 for m in names[:i]])
        target = names[rng.choice(i, p=w / w.sum())]
        add_edge(names[i], target, int(rng.integers(2, 4)), dept, dept)
    added = 0
    while added < extra_edges[dept]:
        src, tgt = rng.choice(names, size=2, replace=False)
        added += add_edge(str(src), str(tgt), int(rng.integers(1, 4)), dept, dept)

# Cross-department bridges: weak ties between random members
dept_list = list(people)
bridges = 0
while bridges < 14:
    d1, d2 = rng.choice(len(dept_list), size=2, replace=False)
    src = str(rng.choice(people[dept_list[d1]]))
    tgt = str(rng.choice(people[dept_list[d2]]))
    bridges += add_edge(src, tgt, 1, dept_list[d1], dept_list[d2])

df = pd.DataFrame(edge_rows, columns=[SOURCE, TARGET, WEIGHT, SOURCE_DEPT, TARGET_DEPT])

# Plot: reads only df and the constants above
node_ids = list(dict.fromkeys(df[SOURCE].tolist() + df[TARGET].tolist()))
index_of = {node: i for i, node in enumerate(node_ids)}
node_dept = {
    **dict(zip(df[SOURCE], df[SOURCE_DEPT], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_DEPT], strict=True)),
}
dept_names = list(dict.fromkeys(df[SOURCE_DEPT].tolist() + df[TARGET_DEPT].tolist()))
dept_colors = dict(zip(dept_names, IMPRINT_PALETTE, strict=False))
edge_src = df[SOURCE].map(index_of).to_numpy()
edge_tgt = df[TARGET].map(index_of).to_numpy()
edge_weight = df[WEIGHT].to_numpy()

# Fruchterman-Reingold layout with weak centering gravity to avoid empty core
n = len(node_ids)
positions = np.random.default_rng(42).random((n, 2)) * 2 - 1
k = 0.28
gravity = 0.06
iterations = 250
temperature = 1.0

for iteration in range(iterations):
    displacement = np.zeros((n, 2))

    # Repulsive forces between all node pairs
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    np.fill_diagonal(dist, np.inf)
    displacement += ((k * k / dist**2)[:, :, None] * diff).sum(axis=1)

    # Attractive forces along edges, scaled by collaboration weight
    for src, tgt, weight in zip(edge_src, edge_tgt, edge_weight, strict=True):
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        force = (dist * dist / k) * (weight / 3) * (diff / dist)
        displacement[src] -= force
        displacement[tgt] += force

    # Weak gravity toward origin pulls clusters inward
    displacement -= gravity * positions

    # Simulated annealing cooling
    cooling = temperature * (1 - iteration / iterations)
    disp_norm = np.linalg.norm(displacement, axis=1)
    step = np.minimum(disp_norm, cooling * 0.1) / np.where(disp_norm > 0, disp_norm, 1.0)
    positions += displacement * step[:, None]

# Normalize to [0.05, 0.95]
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.9 + 0.05

# Node degrees for size scaling
degrees = np.bincount(np.concatenate([edge_src, edge_tgt]), minlength=n)
node_size = 3.0 + degrees * 0.4

# Panel geometry in points: the data-to-points scale lets distances be judged as drawn
margin = 0.07
PANEL_W_PT, PANEL_H_PT = 8 * 72, 4.5 * 72 - 30
span = positions.max(axis=0) - positions.min(axis=0) + 2 * margin
to_pt = np.array([PANEL_W_PT, PANEL_H_PT]) / span
NODE_RADIUS_PT = node_size * 0.8  # drawn radius of a node
EDGE_GAP_PT = 5.0  # clear ground between a node's rim and a line that does not join it

# Keep lines from running behind nodes they do not join: push such a node off the line
pts = positions * to_pt
for _ in range(400):
    moved = False
    for src, tgt in zip(edge_src, edge_tgt, strict=True):
        seg = pts[tgt] - pts[src]
        seg_len2 = max(float(seg @ seg), 1e-9)
        t = np.clip(((pts - pts[src]) @ seg) / seg_len2, 0.0, 1.0)
        away = pts - (pts[src] + t[:, None] * seg)
        dist = np.linalg.norm(away, axis=1)
        need = NODE_RADIUS_PT + EDGE_GAP_PT
        hit = dist < need
        hit[[src, tgt]] = False
        if hit.any():
            away[dist < 1e-6] = [-seg[1], seg[0]]
            dist = np.maximum(np.linalg.norm(away, axis=1), 1e-9)
            pts[hit] += (away[hit] / dist[hit, None]) * ((need - dist)[hit, None]) * 0.6
            moved = True
    if not moved:
        break
positions = pts / to_pt

# Department centroids — order legend spatially (left → right)
node_depts = [node_dept[node] for node in node_ids]
centroid_x = {dept: np.mean([positions[i, 0] for i in range(n) if node_depts[i] == dept]) for dept in dept_names}
legend_order = sorted(dept_names, key=lambda dept: centroid_x[dept])

node_df = pd.DataFrame(
    {
        "x": positions[:, 0],
        "y": positions[:, 1],
        "group": pd.Categorical(node_depts, categories=legend_order, ordered=True),
        "size": node_size,
        "name": node_ids,
    }
)

# Axis limits sit a fixed margin outside the node cloud
x_lo, x_hi = node_df["x"].min() - margin, node_df["x"].max() + margin
y_lo, y_hi = node_df["y"].min() - margin, node_df["y"].max() + margin
to_pt = np.array([PANEL_W_PT, PANEL_H_PT]) / np.array([x_hi - x_lo, y_hi - y_lo])
pts = positions * to_pt

# Names for the three best-connected people of each department, placed beside their node
LABEL_PT, LABEL_PAD_PT = 8.0, 2.0
LEGEND_BOX_PT = np.array([84.0, 78.0])  # legend footprint in the panel's top-left corner
hub_idx = [
    i
    for dept in dept_names
    for i in sorted((i for i in range(n) if node_depts[i] == dept), key=lambda i: (-degrees[i], i))[:3]
]
label_boxes: list[np.ndarray] = []  # (x0, y0, x1, y1) in points, panel origin at its lower-left corner
label_centers = []
origin = np.array([x_lo, y_lo]) * to_pt
rel = pts - origin
node_boxes = np.column_stack([rel - NODE_RADIUS_PT[:, None], rel + NODE_RADIUS_PT[:, None]])
legend_box = np.array([0.0, PANEL_H_PT - LEGEND_BOX_PT[1], LEGEND_BOX_PT[0], PANEL_H_PT])
caption_box = np.array([0.0, 0.0, PANEL_W_PT, 12.0])


def overlap(a: np.ndarray, b: np.ndarray) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


for i in sorted(hub_idx, key=lambda i: -degrees[i]):
    half_w = 0.62 * LABEL_PT * len(node_ids[i]) / 2 + LABEL_PAD_PT
    half_h = LABEL_PT * 0.6 + LABEL_PAD_PT
    reach = NODE_RADIUS_PT[i] + 7.0
    best = None
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]:
        cx = rel[i, 0] + dx * (reach + half_w * (abs(dx) + 0.0))
        cy = rel[i, 1] + dy * (reach + half_h * abs(dy)) + (0 if dy else 0)
        box = np.array([cx - half_w, cy - half_h, cx + half_w, cy + half_h])
        cost = sum(overlap(box, nb) for j, nb in enumerate(node_boxes) if j != i) * 5
        cost += sum(overlap(box, lb) for lb in label_boxes) * 20
        cost += overlap(box, legend_box) * 20 + overlap(box, caption_box) * 20
        cost += 0 if (0 <= box[0] and box[2] <= PANEL_W_PT and 0 <= box[1] and box[3] <= PANEL_H_PT) else 1e4
        cost += 0.01 * (abs(dx) + abs(dy))
        if best is None or cost < best[0]:
            best = (cost, box, (cx, cy))
    label_boxes.append(best[1])
    label_centers.append((i, best[2]))

hubs = pd.DataFrame(
    {
        "x": [(c[0] + origin[0]) / to_pt[0] for _, c in label_centers],
        "y": [(c[1] + origin[1]) / to_pt[1] for _, c in label_centers],
        "name": [node_ids[i] for i, _ in label_centers],
    }
)

# Split edges into internal (solid) vs. cross-department bridges (dashed), one width scale for both
is_internal = (df[SOURCE_DEPT] == df[TARGET_DEPT]).to_numpy()
edge_df = pd.DataFrame(
    {
        "x": positions[edge_src, 0],
        "y": positions[edge_src, 1],
        "xend": positions[edge_tgt, 0],
        "yend": positions[edge_tgt, 1],
        "thickness": (0.40 + edge_weight * 0.35) * 0.75,
    }
)
internal_edges = edge_df[is_internal]
bridge_edges = edge_df[~is_internal]

EDGE_COLOR = INK_SOFT
BRIDGE_COLOR = INK_MUTED

plot = (
    ggplot()
    # Internal edges — solid, theme-adaptive
    + geom_segment(
        data=internal_edges,
        mapping=aes(x="x", y="y", xend="xend", yend="yend", size="thickness"),
        color=EDGE_COLOR,
        alpha=0.45,
    )
    # Cross-department bridges — dashed, lighter
    + geom_segment(
        data=bridge_edges,
        mapping=aes(x="x", y="y", xend="xend", yend="yend", size="thickness"),
        color=BRIDGE_COLOR,
        alpha=0.65,
        linetype="dashed",
    )
    # Nodes on top, sized by degree
    + geom_point(data=node_df, mapping=aes(x="x", y="y", color="group", size="size"), alpha=0.95, stroke=0.5)
    + geom_label(
        data=hubs,
        mapping=aes(x="x", y="y", label="name"),
        color=INK,
        fill=PAGE_BG,
        size=LABEL_PT,
        fontweight="bold",
        label_size=0,
        boxstyle="square,pad=0.15",
    )
    + scale_color_manual(values=dept_colors, breaks=legend_order)
    + scale_size_identity()
    + guides(color=guide_legend(override_aes={"size": 3}))
    + labs(title="network-force-directed · python · plotnine · anyplot.ai", color="Department")
    + xlim(x_lo, x_hi)
    + ylim(y_lo, y_hi)
    + annotate(
        "text",
        x=(x_lo + x_hi) / 2,
        y=y_lo + 0.005,
        label="Line = two people who work together · width = how closely · dashed = cross-team · node size = number of links",
        size=8,
        color=INK_MUTED,
        ha="center",
        va="top",
    )
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, color=INK, ha="center", margin={"b": 6}),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position=(0.02, 0.98),
        legend_direction="vertical",
        legend_margin=8,
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        panel_grid=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
