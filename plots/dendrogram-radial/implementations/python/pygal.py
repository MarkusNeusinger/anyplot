"""anyplot.ai
dendrogram-radial: Radial Dendrogram
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import importlib
import math
import os
import re
import sys

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import pdist


# Remove current directory from sys.path so loading 'pygal' finds the installed
# package rather than this script (which is also named pygal.py).
_thisdir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p not in ("", _thisdir)]
pygal = importlib.import_module("pygal")
Style = importlib.import_module("pygal.style").Style

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

TITLE = "dendrogram-radial · python · pygal · anyplot.ai"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
LABEL = "Species"  # role: labels
GROUP = "Taxonomic group"  # role: clusters
FEATURES = [
    "Body length (cm)",
    "Top speed (km/h)",
    "Lifespan (years)",
    "Aquatic affinity (0-5)",
    "Sociality (0-5)",
]  # role: feature_
MIXED = "Mixed-group merge"  # legend entry for branches that join different groups

# Data: replace this block with your own table, for example df = pd.read_csv("traits.csv")
# One row per leaf: a label, one numeric column per feature, and the cluster column.
rows = [
    ("Dolphin", "Marine Mammals", 250, 60, 40, 5, 5),
    ("Whale", "Marine Mammals", 600, 40, 60, 5, 4),
    ("Seal", "Marine Mammals", 180, 35, 30, 5, 4),
    ("Sea Lion", "Marine Mammals", 220, 40, 25, 5, 5),
    ("Wolf", "Canines", 120, 60, 12, 1, 5),
    ("Fox", "Canines", 80, 50, 10, 1, 4),
    ("Dog", "Canines", 90, 50, 13, 1, 5),
    ("Coyote", "Canines", 90, 65, 13, 1, 4),
    ("Lion", "Felines", 190, 80, 14, 1, 2),
    ("Tiger", "Felines", 240, 65, 16, 1, 1),
    ("Leopard", "Felines", 150, 58, 15, 1, 1),
    ("Cheetah", "Felines", 130, 110, 12, 1, 1),
    ("Eagle", "Raptors", 85, 160, 25, 1, 1),
    ("Hawk", "Raptors", 55, 190, 20, 1, 1),
    ("Falcon", "Raptors", 45, 320, 15, 1, 1),
    ("Osprey", "Raptors", 58, 130, 20, 2, 1),
    ("Frog", "Amphibians", 8, 6, 8, 3, 3),
    ("Toad", "Amphibians", 10, 3, 10, 3, 3),
    ("Salamander", "Amphibians", 15, 2, 12, 4, 2),
    ("Newt", "Amphibians", 9, 2, 15, 4, 2),
    ("Salmon", "Fish", 100, 60, 6, 5, 4),
    ("Trout", "Fish", 70, 50, 6, 5, 3),
    ("Bass", "Fish", 60, 45, 10, 5, 3),
    ("Pike", "Fish", 110, 55, 15, 5, 2),
]
df = pd.DataFrame(rows, columns=[LABEL, GROUP, *FEATURES])

# Plot: reads only df and the constants above
feature_columns = df.select_dtypes("number").columns.tolist()
df = df.dropna(subset=feature_columns).reset_index(drop=True)
species = df[LABEL].tolist()
leaf_group = df[GROUP].astype(object).fillna("Unassigned").tolist()
group_names = list(dict.fromkeys(leaf_group))
n = len(df)
group_color = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(group_names)}

# Features in different units are standardised to z-scores before the Ward linkage
features = df[feature_columns].to_numpy(dtype=float)
z_scores = (features - features.mean(axis=0)) / np.where(features.std(axis=0) == 0, 1, features.std(axis=0))
Z = linkage(pdist(z_scores), method="ward")

# Leaves at equal angular spacing in dendrogram order; merge radius = 1 - distance / max distance
leaf_order = leaves_list(Z)
node_angle = {int(leaf): 2 * math.pi * i / n for i, leaf in enumerate(leaf_order)}
span = {leaf: (a, a) for leaf, a in node_angle.items()}
node_radius = dict.fromkeys(range(n), 1.0)
node_cluster = dict(enumerate(leaf_group))
for i, (a, b, dist, _) in enumerate(Z):
    a, b, nid = int(a), int(b), n + i
    span[nid] = (min(span[a][0], span[b][0]), max(span[a][1], span[b][1]))
    node_angle[nid] = sum(span[nid]) / 2
    node_radius[nid] = 1.0 - dist / Z[-1][2]
    node_cluster[nid] = node_cluster[a] if node_cluster[a] == node_cluster[b] else MIXED

# pygal drops gaps in an XY series, so each cluster colour is one continuous polyline: a walk down its
# subtree that retraces every edge on the way back (the retraced stretch lies exactly on the first pass).
# Edge of a node = arc at the parent's radius to the node's angle, then the radial segment to the node.
children = {n + i: (int(a), int(b)) for i, (a, b, _, _) in enumerate(Z)}
root = n + len(Z) - 1
edge = {root: [(0.0, 0.0)]}
for nid, kids in children.items():
    for child in kids:
        r_par, r_child = node_radius[nid], node_radius[child]
        theta_par, theta_child = node_angle[nid], node_angle[child]
        arc_theta = np.linspace(theta_par, theta_child, int(abs(theta_child - theta_par) * 60) + 2)
        edge[child] = [(r_par * math.sin(t), r_par * math.cos(t)) for t in arc_theta]
        edge[child].append((r_child * math.sin(theta_child), r_child * math.cos(theta_child)))


def walk(node, key):
    """Points of the walk through `node` and its subtree of colour `key`, ending where it started."""
    last = {"value": edge[node][-1]}
    if node < n:
        last["node"] = {"r": 11}
    elif node == root:
        last["node"] = {"r": 12}
    points = [*edge[node][:-1], last]
    for child in children.get(node, ()):
        if node_cluster[child] == key:
            points += walk(child, key)
    return points + edge[node][-2::-1]


strokes = {name: [] for name in (*group_names, MIXED)}
for node in [root, *range(n + len(Z) - 1)]:
    key = node_cluster[node]
    parent_key = node_cluster[next((p for p, kids in children.items() if node in kids), node)]
    if node == root or key != parent_key:
        strokes[key] += walk(node, key)


# Leaf labels are drawn by the filter below, outside the leaf dots and rotated along the branch
label_theta = {species[i]: node_angle[i] for i in range(n)}

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(*(group_color[g] for g in group_names), INK_SOFT),
    title_font_size=60,
    legend_font_size=44,
    label_font_size=44,
    major_label_font_size=44,
    stroke_width=5,
    opacity="1",
    opacity_hover="1",
)

W = H = 2400
chart = pygal.XY(
    style=custom_style,
    width=W,
    height=H,
    title=TITLE,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=28,
    dots_size=0,
    stroke_style={"width": 5, "linecap": "round", "linejoin": "round"},
    include_x_axis=True,
    margin=40,
    margin_bottom=140,
)
for name in group_names:
    chart.add(name, strokes[name], show_dots=True)
chart.add(MIXED, strokes[MIXED], show_dots=True)

# Equal units on both axes: size the data ranges from the measured plot area so circles stay round
plot_area = re.findall(
    r'<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)" class="background"', chart.render().decode()
)[-1]
view_w, view_h = float(plot_area[0]), float(plot_area[1])
half = 1.36
chart.xrange = (-half * view_w / min(view_w, view_h), half * view_w / min(view_w, view_h))
chart.range = (-half * view_h / min(view_w, view_h), half * view_h / min(view_w, view_h))


def add_labels(svg):
    """Rotated leaf labels outside the leaf dots, found from the pixel positions of the leaf dots."""
    ns = svg.tag.split("}")[0] + "}" if svg.tag.startswith("{") else ""
    parents = {child: parent for parent in svg.iter() for child in parent}
    dots = [c for c in svg.iter(f"{ns}circle") if c.get("r") == "11"]
    cx = sum(float(c.get("cx")) for c in dots) / len(dots)
    cy = sum(float(c.get("cy")) for c in dots) / len(dots)
    for dot in dots:
        x, y = float(dot.get("cx")), float(dot.get("cy"))
        # the leaf is the species whose angle (clockwise from the top) matches the dot
        theta = math.atan2(x - cx, cy - y) % (2 * math.pi)
        name = min(species, key=lambda s: abs((label_theta[s] - theta + math.pi) % (2 * math.pi) - math.pi))
        angle = math.degrees(math.atan2(y - cy, x - cx)) % 360
        flip = 90 < angle < 270
        dx, dy = x - cx, y - cy
        norm = math.hypot(dx, dy)
        tx, ty = x + dx / norm * 36, y + dy / norm * 36
        text = svg.makeelement(
            f"{ns}text",
            {
                "x": f"{tx:.1f}",
                "y": f"{ty:.1f}",
                "transform": f"rotate({angle + 180 if flip else angle:.1f},{tx:.1f},{ty:.1f})",
                "text-anchor": "end" if flip else "start",
                "dominant-baseline": "middle",
                "font-family": "sans-serif",
                "font-size": "44",
                "font-weight": "500",
                "style": f"fill:{group_color[leaf_group[species.index(name)]]}",
            },
        )
        text.text = name
        parents[dot].append(text)  # same group as the dot, so the plot's translation applies
    return svg


chart.add_xml_filter(add_labels)
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
