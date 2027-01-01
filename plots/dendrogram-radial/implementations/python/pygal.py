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

import cairosvg
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage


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
CAPTION = "Honeys by floral source · radius = merge distance"

# Imprint palette: all eight positions, one per floral source in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
NAME = "Honey"  # role: labels
SOURCE = "Floral source"  # role: clusters
FEATURES = ["Color (mm Pfund)", "Conductivity (mS/cm)", "Fructose/glucose ratio", "Diastase number"]  # role: feature_

# Data: replace this block with your own table, for example df = pd.read_csv("honeys.csv")
# One row per leaf: its name, its cluster, and one numeric column per feature.
rng = np.random.default_rng(7)
profiles = {  # typical color, conductivity, fructose/glucose ratio, diastase number
    "Acacia": (12, 0.15, 1.55, 11),
    "Rapeseed": (22, 0.25, 0.95, 17),
    "Sunflower": (45, 0.35, 1.10, 9),
    "Linden": (55, 0.70, 1.25, 24),
    "Heather": (110, 0.60, 0.90, 30),
    "Chestnut": (120, 1.30, 1.35, 20),
}
spread = np.array([0.05, 0.05, 0.04, 0.06])
rows = []
for source, profile in profiles.items():
    for k in range(4):
        values = np.array(profile) * (1 + rng.normal(0, spread))
        rows.append((f"{source} {k + 1}", source, *values))
df = pd.DataFrame(rows, columns=[NAME, SOURCE, *FEATURES])

# Plot: reads only df and the constants above
# A leaf with a missing measurement is left out before the linkage
df = df.dropna().reset_index(drop=True)
names = df[NAME].tolist()
leaf_source = df[SOURCE].tolist()
sources = list(dict.fromkeys(leaf_source))
n = len(names)

# Ward linkage on z-scored features, so no single unit dominates the distances
features = df[FEATURES].to_numpy(dtype=float)
z = (features - features.mean(axis=0)) / features.std(axis=0)
Z = linkage(z, method="ward")

# Leaves at equal angular spacing in dendrogram order; merge radius falls with merge distance
leaf_order = leaves_list(Z)
angle = {int(leaf): 2 * math.pi * i / n for i, leaf in enumerate(leaf_order)}
radius = dict.fromkeys(range(n), 1.0)
cluster = dict(enumerate(leaf_source))
for i, (a, b, dist, _) in enumerate(Z):
    a, b, node = int(a), int(b), n + i
    radius[node] = 1 - dist / Z[-1][2]
    angle[node] = (angle[a] + angle[b]) / 2
    cluster[node] = cluster[a] if cluster[a] == cluster[b] else None


def polar(r, theta):
    return (r * math.sin(theta), r * math.cos(theta))


def edge(node, child):
    """Arc at the parent's radius to the child's angle, then out along the child's radius."""
    r_parent, r_child = radius[node], radius[child]
    steps = max(2, int(abs(angle[child] - angle[node]) / 0.04))
    arc = [polar(r_parent, angle[node] + (angle[child] - angle[node]) * s / steps) for s in range(steps + 1)]
    return arc + [polar(r_child, angle[child])]


# One series per color: a source's branches, the mixed-source branches; interruptions split the edges
edges = {source: [] for source in sources} | {None: []}
for i, (a, b, _, _) in enumerate(Z):
    for child in (int(a), int(b)):
        edges[cluster[child]] += edge(n + i, child) + [None]

# Canvas: square, with the plot box given equal units in x and y (measured from the rendered chart)
W = H = 2400
HALF_X = 1.62
HALF_Y = HALF_X * 2088 / 2360

chart_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE[: len(sources)] + (INK_SOFT,) + IMPRINT_PALETTE[: len(sources)],
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_opacity="1",
    opacity="1",
    dot_opacity="1",
)

chart = pygal.XY(
    width=W,
    height=H,
    style=chart_style,
    title=TITLE,
    x_title=CAPTION,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(-HALF_X, HALF_X),
    range=(-HALF_Y, HALF_Y),
    legend_at_bottom=True,
    legend_at_bottom_columns=len(sources),
    legend_box_size=28,
    allow_interruptions=True,
    dots_size=14,
    truncate_legend=-1,
)

# Leaf dots carry the legend and the hover text: name and floral source
for source in sources:
    leaves = [i for i in range(n) if leaf_source[i] == source]
    chart.add(
        source,
        [{"value": polar(1.0, angle[i]), "label": f"{names[i]} · {source}"} for i in leaves],
        stroke=False,
        formatter=lambda p: "",
    )
# Branches: mixed-source first, then one series per source, in the legend-free slots
BRANCH = {"width": 6, "linecap": "round", "linejoin": "round"}
chart.add(None, edges[None], show_dots=False, stroke_style=BRANCH)
for source in sources:
    chart.add(None, edges[source], show_dots=False, stroke_style=BRANCH)

svg = chart.render().decode()

# Leaf names turned along their radii, just outside the dots
origin = re.search(
    r'<g transform="translate\((\d+), (\d+)\)" class="plot">\s*<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)"',
    svg,
)
plot_x, plot_y, plot_w, plot_h = (float(v) for v in origin.groups())
labels = []
for i in range(n):
    x, y = polar(1.0 + 0.045, angle[i])
    px = plot_x + (x + HALF_X) / (2 * HALF_X) * plot_w
    py = plot_y + (HALF_Y - y) / (2 * HALF_Y) * plot_h
    turn = math.degrees(angle[i] - math.pi / 2)
    right_half = math.sin(angle[i]) >= 0
    rot, anchor = (turn, "start") if right_half else (turn + 180, "end")
    labels.append(
        f'<text x="{px:.1f}" y="{py:.1f}" transform="rotate({rot:.1f} {px:.1f} {py:.1f})" text-anchor="{anchor}" '
        f'dominant-baseline="central" font-family="sans-serif" font-size="38" fill="{INK}">{names[i]}</text>'
    )
svg = svg.replace("</svg>", "".join(labels) + "</svg>")
# cairosvg ignores the stylesheet's stroke width, so the branch paths carry it inline
svg = svg.replace('class="line reactive nofill"', 'class="line reactive nofill" style="stroke-width:6"')

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png", output_width=W, output_height=H)
