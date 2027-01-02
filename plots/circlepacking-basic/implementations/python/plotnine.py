"""anyplot.ai
circlepacking-basic: Circle Packing Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_polygon,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_identity,
    scale_fill_manual,
    scale_size_identity,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per hierarchy level in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAP = 0.05  # space between sibling circles, as a share of the mean sibling radius
BAND = 0.42  # empty cap at the top of a parent that carries its name, as a share of its content radius
CHAR_WIDTH = 0.0037  # width of one bold label character per point of font size, in root radii

# Columns: set these to your table's column names
NODE = "Node"  # role: id
PARENT = "Parent"  # role: parent
VALUE = "Value (USD thousand)"  # role: value
LABEL = "Name"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("hierarchy.csv")
# Investment portfolio: root -> asset classes -> holdings; only holdings carry a value
df = pd.DataFrame(
    [
        ("portfolio", None, np.nan, "Portfolio"),
        ("stocks", "portfolio", np.nan, "Stocks"),
        ("bonds", "portfolio", np.nan, "Bonds"),
        ("realestate", "portfolio", np.nan, "Real Estate"),
        ("tech", "stocks", 180000, "Tech"),
        ("healthcare", "stocks", 150000, "Healthcare"),
        ("finance", "stocks", 120000, "Finance"),
        ("consumer", "stocks", 90000, "Consumer"),
        ("industrials", "stocks", 70000, "Industrials"),
        ("energy", "stocks", 50000, "Energy"),
        ("utilities", "stocks", 25000, "Utilities"),
        ("corp", "bonds", 150000, "Corporate"),
        ("govt", "bonds", 100000, "Government"),
        ("muni", "bonds", 60000, "Municipal"),
        ("highyield", "bonds", 35000, "High Yield"),
        ("tips", "bonds", 20000, "TIPS"),
        ("commercial", "realestate", 120000, "Commercial"),
        ("residential", "realestate", 80000, "Residential"),
        ("industrialre", "realestate", 55000, "Logistics"),
        ("retail", "realestate", 30000, "Retail"),
        ("land", "realestate", 15000, "Land"),
    ],
    columns=[NODE, PARENT, VALUE, LABEL],
)


# Plot: reads only df and the constants above
def pack(radii):
    """Greedy front packing: each circle touches two placed ones, nearest the centroid."""
    xs, ys = [0.0], [0.0]
    if len(radii) > 1:
        xs.append(radii[0] + radii[1])
        ys.append(0.0)
    for k in range(2, len(radii)):
        r = radii[k]
        cx = np.average(xs, weights=np.square(radii[:k]))
        cy = np.average(ys, weights=np.square(radii[:k]))
        best, best_d = None, np.inf
        for i in range(k):
            for j in range(i + 1, k):
                dx, dy = xs[j] - xs[i], ys[j] - ys[i]
                d = np.hypot(dx, dy)
                di, dj = radii[i] + r, radii[j] + r
                if d > di + dj or d < abs(di - dj) or d == 0:
                    continue
                a = (di**2 - dj**2 + d**2) / (2 * d)
                h = np.sqrt(max(di**2 - a**2, 0.0))
                for sign in (1, -1):
                    px = xs[i] + a * dx / d - sign * h * dy / d
                    py = ys[i] + a * dy / d + sign * h * dx / d
                    gaps = np.hypot(np.array(xs) - px, np.array(ys) - py) - (np.array(radii[:k]) + r)
                    dist = np.hypot(px - cx, py - cy)
                    if gaps.min() > -1e-9 and dist < best_d:
                        best, best_d = (px, py), dist
        if best is None:  # no tangent spot found: park the circle beside the others
            best = (max(np.array(xs) + np.array(radii[:k])) + r, 0.0)
        xs.append(best[0])
        ys.append(best[1])
    return np.array(xs), np.array(ys)


def enclose(xs, ys, radii, rounds=600):
    """Centre and radius of a circle holding every circle (Badoiu-Clarkson iteration)."""
    cx, cy = xs.mean(), ys.mean()
    for k in range(1, rounds):
        far = np.argmax(np.hypot(xs - cx, ys - cy) + radii)
        cx += (xs[far] - cx) / (k + 1)
        cy += (ys[far] - cy) / (k + 1)
    return cx, cy, (np.hypot(xs - cx, ys - cy) + radii).max()


table = df.dropna(subset=[NODE]).drop_duplicates(NODE).set_index(NODE)
ids = set(table.index)
parent_of = table[PARENT].where(table[PARENT].isin(ids))
is_parent = set(parent_of.dropna())
# A holding without a value is left out; a node whose parent is unknown becomes a top-level node
keep = [n for n in table.index if n in is_parent or pd.notna(table.at[n, VALUE])]
children = {}
for node in keep:
    if pd.notna(parent_of[node]) and parent_of[node] in keep:
        children.setdefault(parent_of[node], []).append(node)
roots = [n for n in keep if pd.isna(parent_of[n]) or parent_of[n] not in keep]
VIRTUAL = "\0root"  # outer circle drawn when the table has several top-level nodes
root = roots[0]
if len(roots) != 1:
    root = VIRTUAL
    children[VIRTUAL] = roots
value_of = table[VALUE]


def layout(node, is_root):
    """Circle of a node and all its descendants, relative to the node's own centre."""
    kids = children.get(node, [])
    if not kids:
        return np.sqrt(value_of[node]), {}, 0.0
    parts = [layout(kid, False) for kid in kids]
    order = [int(i) for i in np.argsort([-p[0] for p in parts])]
    radii = np.array([parts[i][0] for i in order])
    padded = radii * (1 + GAP) + GAP * radii.mean()
    xs, ys = pack(list(padded))
    cx, cy, content = enclose(xs, ys, padded)
    band = 0 if is_root else BAND * content
    shift = band / 2
    shapes = {}
    for pos, i in enumerate(order):
        ox, oy = xs[pos] - cx, ys[pos] - cy - shift
        shapes[kids[i]] = (ox, oy, parts[i][0], parts[i][2])
        for sub, (sx, sy, sr, sband) in parts[i][1].items():
            shapes[sub] = (sx + ox, sy + oy, sr, sband)
    return content + shift, shapes, band


root_r, shapes, _ = layout(root, True)
shapes[root] = (0.0, 0.0, root_r, 0.0)

# Depth of every drawn node, walking down from the root
depth = {root: 0}
queue = [root]
for node in queue:
    for kid in children.get(node, []):
        depth[kid] = depth[node] + 1
        queue.append(kid)

# Circle outlines as polygons, drawn from the outermost level inward; the root radius is 1
angles = np.linspace(0, 2 * np.pi, 96)
level_names = {d: f"Level {d}" for d in sorted(set(depth.values()))}
polygon_rows = []
for node in sorted(shapes, key=lambda n: depth[n]):
    x, y, r, _ = shapes[node]
    polygon_rows.append(
        pd.DataFrame(
            {
                "node": node,
                "x": (x + r * np.cos(angles)) / root_r,
                "y": (y + r * np.sin(angles)) / root_r,
                "level": level_names[depth[node]],
            }
        )
    )
df_circles = pd.concat(polygon_rows, ignore_index=True)

# Labels: parent names sit in the empty cap of their circle, holdings in their own centre
# when the name fits; text colour is fixed per fill for contrast in both themes
names = table[LABEL].fillna("").astype(str)
label_rows = []
for node, (x, y, r, band) in shapes.items():
    if node == root:
        continue
    if band > 0:
        label_rows.append(
            {"x": x / root_r, "y": (y + r - band * 0.6) / root_r, "label": names[node], "size": 10, "ink": "#1A1A17"}
        )
    elif not children.get(node):
        # A name with a space may stand on two lines; it is shown when its longest line fits the circle
        words = names[node].split(" ")
        text = (
            names[node]
            if len(words) == 1
            else " ".join(words[: (len(words) + 1) // 2]) + "\n" + " ".join(words[(len(words) + 1) // 2 :])
        )
        if 2 * r / root_r * 0.99 >= max(len(line) for line in text.split("\n")) * CHAR_WIDTH * 8:
            label_rows.append({"x": x / root_r, "y": y / root_r, "label": text, "size": 8, "ink": "#FAF8F1"})
df_labels = pd.DataFrame(label_rows, columns=["x", "y", "label", "size", "ink"])

plot = (
    ggplot()
    + geom_polygon(df_circles, aes(x="x", y="y", group="node", fill="level"), color=INK_SOFT, size=0.3)
    + geom_text(df_labels, aes(x="x", y="y", label="label", size="size", color="ink"), fontweight="bold")
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=list(level_names.values()))
    + scale_size_identity()
    + scale_color_identity()
    + coord_fixed(ratio=1)
    + labs(title="circlepacking-basic · python · plotnine · anyplot.ai", fill="Hierarchy level")
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=13, ha="center", weight="bold", color=INK, margin={"t": 14, "b": 10}),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=9, color=INK_SOFT),
        legend_title=element_text(size=10, weight="bold", color=INK),
        legend_position="bottom",
        legend_direction="horizontal",
    )
    + guides(fill=guide_legend(title="Hierarchy level"))
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, verbose=False)
