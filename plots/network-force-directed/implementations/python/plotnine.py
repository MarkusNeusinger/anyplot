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
    element_blank,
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
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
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
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            force = (k * k / dist) * (diff / dist)
            displacement[i] += force
            displacement[j] -= force

    # Attractive forces along edges, scaled by collaboration weight
    for src, tgt, weight in zip(edge_src, edge_tgt, edge_weight, strict=True):
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        force = (dist * dist / k) * (weight / 3) * (diff / dist)
        displacement[src] -= force
        displacement[tgt] += force

    # Weak gravity toward origin pulls clusters inward
    for i in range(n):
        displacement[i] += gravity * (-positions[i])

    # Simulated annealing cooling
    cooling = temperature * (1 - iteration / iterations)
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, cooling * 0.1)

# Node degrees for size scaling and label choice
degrees = np.bincount(np.concatenate([edge_src, edge_tgt]), minlength=n)
node_size = 3.0 + degrees * 0.4
# Marker diameter in points is size * sqrt(pi); radius in inches, stroke included
node_radius = (node_size * np.sqrt(np.pi) / 2 + 0.5) / 72

# Scale the layout to the panel in inches, so one data unit is one inch on both axes
PANEL_W, PANEL_H, PAD = 7.8, 3.7, 0.45
span = positions.max(axis=0) - positions.min(axis=0) + 1e-6
positions = (positions - positions.min(axis=0)) / span * [PANEL_W - 2 * PAD, PANEL_H - 2 * PAD]

# Clearance: no line runs behind a node it does not join, and no two nodes sit on each other
for _ in range(400):
    moved = False
    for a, b in zip(edge_src, edge_tgt, strict=True):
        seg = positions[b] - positions[a]
        t = np.clip((positions - positions[a]) @ seg / (seg @ seg + 1e-12), 0, 1)
        away = positions - (positions[a] + t[:, None] * seg)
        dist = np.linalg.norm(away, axis=1)
        need = node_radius + 0.03
        for c in np.flatnonzero(dist < need):
            if c in (a, b):
                continue
            normal = np.array([-seg[1], seg[0]]) / (np.linalg.norm(seg) + 1e-12)
            direction = away[c] / dist[c] if dist[c] > 1e-9 else normal
            positions[c] += direction * (need[c] - dist[c] + 0.005)
            moved = True
    if not moved:
        break

# Axis limits sit a fixed margin outside the node cloud, widened to the panel's aspect ratio
x_lo, y_lo = positions.min(axis=0) - PAD
x_hi, y_hi = positions.max(axis=0) + PAD
if (x_hi - x_lo) / (y_hi - y_lo) > PANEL_W / PANEL_H:
    y_mid, y_half = (y_lo + y_hi) / 2, (x_hi - x_lo) * PANEL_H / PANEL_W / 2
    y_lo, y_hi = y_mid - y_half, y_mid + y_half
else:
    x_mid, x_half = (x_lo + x_hi) / 2, (y_hi - y_lo) * PANEL_W / PANEL_H / 2
    x_lo, x_hi = x_mid - x_half, x_mid + x_half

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

# One line-width scale for solid and dashed lines: the weight sets the width
is_internal = (df[SOURCE_DEPT] == df[TARGET_DEPT]).to_numpy()
edge_df = pd.DataFrame(
    {
        "x": positions[edge_src, 0],
        "y": positions[edge_src, 1],
        "xend": positions[edge_tgt, 0],
        "yend": positions[edge_tgt, 1],
        "thickness": 0.75 * (0.40 + edge_weight * 0.35),
    }
)
internal_edges = edge_df[is_internal]
bridge_edges = edge_df[~is_internal]

EDGE_COLOR = INK_SOFT
BRIDGE_COLOR = INK_MUTED

# Names for the three best-connected people of each department, each in the free spot beside its node
order = np.argsort(-degrees, kind="stable")
hub_ids = []
for dept in dept_names:
    hub_ids += [int(i) for i in order if node_depts[i] == dept][:3]
hub_ids.sort(key=lambda i: -degrees[i])

LABEL_PT = 8
legend_rect = (x_lo, y_hi - 1.15, x_lo + 1.35, y_hi)  # top-left legend box, in inches
samples = np.linspace(0, 1, 80)[None, :, None]
line_points = (positions[edge_src][:, None, :] * (1 - samples) + positions[edge_tgt][:, None, :] * samples).reshape(
    -1, 2
)
placed: list[tuple[float, float, float, float]] = []
label_rows = []
for i in hub_ids:
    half_w = len(node_ids[i]) * LABEL_PT * 0.62 / 72 / 2 + 0.02
    half_h = LABEL_PT * 0.75 / 72 / 2 + 0.02
    best_cost, best_center, best_rect = np.inf, positions[i], (0.0, 0.0, 0.0, 0.0)
    for gap in (0.01, 0.03, 0.06, 0.1, 0.15):
        for angle in np.radians(np.arange(0, 360, 10)):
            direction = np.array([np.cos(angle), np.sin(angle)])
            cx, cy = positions[i] + direction * (node_radius[i] + gap) + direction * [half_w, half_h]
            rect = (cx - half_w, cy - half_h, cx + half_w, cy + half_h)
            crossing = np.sum(
                (line_points[:, 0] > rect[0])
                & (line_points[:, 0] < rect[2])
                & (line_points[:, 1] > rect[1])
                & (line_points[:, 1] < rect[3])
            )
            nearest = np.clip(positions, [rect[0], rect[1]], [rect[2], rect[3]])
            gap_to_node = np.linalg.norm(positions - nearest, axis=1) - node_radius
            covered = np.sum(gap_to_node < 0.015)
            # A name stays nearest to its own node, so no reader can take it for a neighbour's
            crowded = np.sum(np.clip(0.16 - np.delete(gap_to_node, i), 0, None))
            clashes = sum(
                rect[0] < o[2] and o[0] < rect[2] and rect[1] < o[3] and o[1] < rect[3] for o in (*placed, legend_rect)
            )
            outside = rect[0] < x_lo or rect[2] > x_hi or rect[1] < y_lo or rect[3] > y_hi
            diagonal = abs(np.sin(2 * angle)) > 0.5
            cost = 100 * crossing + 1000 * (covered + clashes + outside) + 300 * crowded + 400 * gap + 10 * diagonal
            if cost < best_cost:
                best_cost, best_center, best_rect = cost, np.array([cx, cy]), rect
    placed.append(best_rect)
    label_rows.append((best_center[0], best_center[1], node_ids[i]))
label_df = pd.DataFrame(label_rows, columns=["x", "y", "name"])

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
    + geom_text(data=label_df, mapping=aes(x="x", y="y", label="name"), color=INK, size=LABEL_PT, fontweight="bold")
    + scale_color_manual(values=dept_colors, breaks=legend_order)
    + scale_size_identity()
    + scale_x_continuous(limits=(x_lo, x_hi), expand=(0, 0))
    + scale_y_continuous(limits=(y_lo, y_hi), expand=(0, 0))
    + guides(color=guide_legend(override_aes={"size": 3}))
    + labs(
        title="network-force-directed · python · plotnine · anyplot.ai",
        color="Department",
        caption="Line = two people who work together · width = how closely · dashed = cross-team · "
        "node size = number of links",
    )
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, color=INK, ha="center", margin={"b": 6}),
        plot_caption=element_text(size=8, color=INK_MUTED, ha="center"),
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
