""" anyplot.ai
network-weighted: Weighted Network Graph with Edge Thickness
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os
import re
import sys
from pathlib import Path


# Work around filename/module name conflict
script_dir = Path(__file__).parent
while str(script_dir) in sys.path:
    sys.path.remove(str(script_dir))

import cairosvg  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per main source in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
EDGE_WIDTH_MIN = 4  # stroke width in px of the lightest edge
EDGE_WIDTH_MAX = 22  # stroke width in px of the heaviest edge
PLOT_W, PLOT_H = 3000, 1200  # data units of the plot area, about one pixel each
LAYOUT_TRIALS = 100  # random starts of the force layout; the cleanest one is drawn

# Columns: set these to your table's column names
REGION_A = "Region A"  # role: source
REGION_B = "Region B"  # role: target
ENERGY = "Energy exchanged (GWh per year)"  # role: weight
SOURCE_A = "Main source A"  # role: source_group
SOURCE_B = "Main source B"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
main_source = {
    "Brightwater": "Wind",
    "Highmoor": "Wind",
    "Saltmarsh": "Wind",
    "Eastfold": "Wind",
    "Ironvale": "Gas",
    "Redcliff": "Gas",
    "Stonehaven": "Gas",
    "Marrowdale": "Gas",
    "Silverlake": "Hydro",
    "Coldharbour": "Hydro",
    "Pinecrest": "Hydro",
    "Dunmere": "Solar",
    "Oakridge": "Solar",
    "Thornby": "Solar",
}
df = pd.DataFrame(
    [
        ("Ironvale", "Brightwater", 6400),
        ("Ironvale", "Redcliff", 5600),
        ("Silverlake", "Highmoor", 4800),
        ("Ironvale", "Stonehaven", 2300),
        ("Brightwater", "Saltmarsh", 1900),
        ("Brightwater", "Highmoor", 1500),
        ("Redcliff", "Marrowdale", 2100),
        ("Redcliff", "Dunmere", 1100),
        ("Silverlake", "Coldharbour", 2400),
        ("Silverlake", "Pinecrest", 900),
        ("Highmoor", "Coldharbour", 1300),
        ("Saltmarsh", "Eastfold", 1700),
        ("Eastfold", "Oakridge", 800),
        ("Stonehaven", "Marrowdale", 1400),
        ("Stonehaven", "Thornby", 600),
        ("Marrowdale", "Dunmere", 1000),
        ("Dunmere", "Oakridge", 700),
        ("Oakridge", "Thornby", 400),
        ("Pinecrest", "Coldharbour", 500),
        ("Pinecrest", "Thornby", 300),
        ("Brightwater", "Silverlake", 1200),
        ("Saltmarsh", "Highmoor", 600),
        ("Eastfold", "Brightwater", 350),
        ("Marrowdale", "Thornby", 200),
        ("Coldharbour", "Eastfold", 450),
    ],
    columns=[REGION_A, REGION_B, ENERGY],
)
df[SOURCE_A] = df[REGION_A].map(main_source)
df[SOURCE_B] = df[REGION_B].map(main_source)

# Plot: reads only df and the constants above
node_list = list(pd.unique(df[[REGION_A, REGION_B]].to_numpy().ravel()))
n = len(node_list)
node_idx = {name: i for i, name in enumerate(node_list)}
src_idx = df[REGION_A].map(node_idx).to_numpy()
tgt_idx = df[REGION_B].map(node_idx).to_numpy()
weights = df[ENERGY].to_numpy(dtype=float)

# Node size encodes the total energy exchanged (sum of connected edge weights)
degree = np.bincount(src_idx, weights, minlength=n) + np.bincount(tgt_idx, weights, minlength=n)
degree_norm = (degree - degree.min()) / max(degree.max() - degree.min(), 1e-6)
radius = 22 + degree_norm * 34

# Edge width grows linearly with the weight
lo, hi = weights.min(), weights.max()
edge_width = EDGE_WIDTH_MIN + (weights - lo) / max(hi - lo, 1e-6) * (EDGE_WIDTH_MAX - EDGE_WIDTH_MIN)

# Force-directed layout: pairwise repulsion, weighted attraction along edges. Several random starts
# are tried; the one with no edge through a foreign node and the fewest crossings is kept.
box_lo = np.array([260.0, 110.0])
box_hi = np.array([PLOT_W - 260.0, PLOT_H - 110.0])
k = 1.5 / np.sqrt(n)
foreign = np.ones((n, len(weights)), dtype=bool)
foreign[src_idx, np.arange(len(weights))] = False
foreign[tgt_idx, np.arange(len(weights))] = False
shares_end = (
    (src_idx[:, None] == src_idx[None, :])
    | (src_idx[:, None] == tgt_idx[None, :])
    | (tgt_idx[:, None] == src_idx[None, :])
    | (tgt_idx[:, None] == tgt_idx[None, :])
)
best_cost, pos = np.inf, None
for trial in range(LAYOUT_TRIALS):
    rng = np.random.default_rng(trial)
    cand = rng.random((n, 2)) * 2 - 1
    t = 0.5
    for _ in range(300):
        delta = cand[:, None, :] - cand[None, :, :]
        dist = np.maximum(np.linalg.norm(delta, axis=2), 0.01)
        np.fill_diagonal(dist, np.inf)
        disp = (delta / dist[:, :, None] * (k * k / dist * 1.5)[:, :, None]).sum(axis=1)
        edge_delta = cand[src_idx] - cand[tgt_idx]
        edge_dist = np.maximum(np.linalg.norm(edge_delta, axis=1), 0.01)
        pull = (edge_delta / edge_dist[:, None]) * (edge_dist**2 / k * (0.4 + 3 * weights / hi))[:, None]
        np.subtract.at(disp, src_idx, pull)
        np.add.at(disp, tgt_idx, pull)
        disp_norm = np.maximum(np.linalg.norm(disp, axis=1), 0.01)
        cand += disp / disp_norm[:, None] * np.minimum(disp_norm, t)[:, None]
        t *= 0.97
    cand = (cand - cand.min(axis=0)) / (cand.max(axis=0) - cand.min(axis=0) + 1e-6)
    cand = box_lo + cand * (box_hi - box_lo)

    # Distance of every node to every edge segment
    a, b = cand[src_idx], cand[tgt_idx]
    ab = b - a
    tt = np.clip(((cand[:, None, :] - a[None]) * ab[None]).sum(axis=2) / (ab**2).sum(axis=1)[None], 0, 1)
    d_edge = np.linalg.norm(cand[:, None, :] - (a[None] + tt[:, :, None] * ab[None]), axis=2)
    behind = (foreign & (d_edge < radius[:, None] + edge_width[None] / 2 + 14)).sum()
    d_node = np.linalg.norm(cand[:, None, :] - cand[None, :, :], axis=2) + np.eye(n) * 1e6
    touching = (d_node < radius[:, None] + radius[None, :] + 60).sum() // 2

    # Edge crossings between edges that share no node
    da, db = a[None] - a[:, None], b[None] - a[:, None]
    ea, eb = a[:, None] - a[None], b[:, None] - a[None]
    s1 = np.sign(ab[:, None, 0] * da[..., 1] - ab[:, None, 1] * da[..., 0]) * np.sign(
        ab[:, None, 0] * db[..., 1] - ab[:, None, 1] * db[..., 0]
    )
    s2 = np.sign(ab[None, :, 0] * ea[..., 1] - ab[None, :, 1] * ea[..., 0]) * np.sign(
        ab[None, :, 0] * eb[..., 1] - ab[None, :, 1] * eb[..., 0]
    )
    crossings = ((s1 < 0) & (s2 < 0) & ~shares_end).sum() // 2
    # Strong ties should be short: weight-averaged edge length, in 1/100 of the plot width
    long_ties = (weights / hi * np.linalg.norm(ab, axis=1)).sum() / weights.size / PLOT_W * 100
    cost = 1000 * (behind + touching) + crossings + long_ties
    if cost < best_cost:
        best_cost, pos = cost, cand.copy()

# pygal's y axis points up, the layout above counts pixels down
pos[:, 1] = PLOT_H - pos[:, 1]

node_sources = pd.concat(
    [
        df[[REGION_A, SOURCE_A]].set_axis(["node", "source"], axis=1),
        df[[REGION_B, SOURCE_B]].set_axis(["node", "source"], axis=1),
    ]
).drop_duplicates("node")
node_sources = node_sources.set_index("node")["source"].reindex(node_list).fillna("Other")
source_order = list(pd.unique(node_sources))
point_order = np.concatenate([np.flatnonzero(node_sources.to_numpy() == s) for s in source_order])

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=40,
    value_font_size=44,
    value_label_font_size=44,
    value_colors=(INK,) * len(source_order),
    stroke_opacity=0.75,
    stroke_opacity_hover=0.75,
    opacity=0.95,
    opacity_hover=1,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="network-weighted · python · pygal · anyplot.ai",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(source_order),
    legend_box_size=40,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    stroke=False,
    range=(0, PLOT_H),
    xrange=(0, PLOT_W),
    print_labels=False,
    print_values=False,
    margin=60,
    margin_bottom=330,
)
for source in source_order:
    points = [
        {
            "value": tuple(pos[j]),
            "label": node_list[j],
            "node": {"r": radius[j]},
            "formatter": lambda _, total=degree[j]: f"{total:,.0f} GWh per year in total",
        }
        for j in np.flatnonzero(node_sources.to_numpy() == source)
    ]
    chart.add(source, points, dots_size=40)

svg = chart.render().decode("utf-8")

# Map data coordinates to SVG pixels with a linear fit over the rendered node discs
discs = np.array(re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', svg), dtype=float)[: len(point_order)]
placed = pos[point_order]
fit_x = np.polyfit(placed[:, 0], discs[:, 0], 1)
fit_y = np.polyfit(placed[:, 1], discs[:, 1], 1)
pix = np.column_stack([np.polyval(fit_x, pos[:, 0]), np.polyval(fit_y, pos[:, 1])])

# Edges: one line per row of df, drawn heaviest first beneath the nodes
edge_lines = "".join(
    f'<line x1="{pix[src_idx[e], 0]:.1f}" y1="{pix[src_idx[e], 1]:.1f}" '
    f'x2="{pix[tgt_idx[e], 0]:.1f}" y2="{pix[tgt_idx[e], 1]:.1f}" '
    f'stroke="{INK_MUTED}" stroke-width="{edge_width[e]:.2f}" stroke-linecap="round" opacity="0.7"/>'
    for e in np.argsort(-weights)
)

# Edge-width key: three weights drawn with the width the edges of that weight have
key_y = 1800 - 210
header = "Edge width = energy exchanged (GWh per year):"
key = f'<text x="120" y="{key_y + 14}" font-size="40" font-weight="bold" fill="{INK}">{header}</text>'
key_x = 120 + int(len(header) * 24.5) + 50
for w in np.round(np.linspace(lo, hi, 3), -2):
    width = EDGE_WIDTH_MIN + (w - lo) / max(hi - lo, 1e-6) * (EDGE_WIDTH_MAX - EDGE_WIDTH_MIN)
    key += (
        f'<line x1="{key_x}" y1="{key_y}" x2="{key_x + 90}" y2="{key_y}" stroke="{INK_MUTED}" '
        f'stroke-width="{width:.2f}" stroke-linecap="round"/>'
        f'<text x="{key_x + 110}" y="{key_y + 14}" font-size="38" fill="{INK_SOFT}">{w:,.0f}</text>'
    )
    key_x += 110 + int(len(f"{w:,.0f}") * 23) + 90

# Node labels: each name goes where its box crosses no edge, node or other label
CHAR_W, LABEL_H = 26.5, 44
candidates = np.deg2rad(np.arange(0, 360, 15))
samples = np.linspace(0, 1, 80)[None, :, None]
seg_a = pix[src_idx][:, None, :]
seg_pts = (seg_a + samples * (pix[tgt_idx][:, None, :] - seg_a)).reshape(-1, 2)
seg_pad = np.repeat(edge_width / 2, 80)
placed_boxes = []
label_pos = {}
for j in np.argsort(-radius):
    name = node_list[j]
    half = np.array([len(name) * CHAR_W / 2, LABEL_H / 2])
    best_cost, best_center = np.inf, None
    for reach in (16, 40):
        for ang in candidates:
            direction = np.array([np.cos(ang), np.sin(ang)])
            center = pix[j] + direction * (radius[j] + reach) + direction * half
            near = np.abs(seg_pts - center) < (half + seg_pad[:, None] + 6)
            hits_edge = (near.all(axis=1)).sum()
            gap = np.maximum(np.abs(pix - center) - half, 0)
            hits_node = (np.linalg.norm(gap, axis=1) < radius + 8).sum()
            hits_label = sum((np.abs(center - c) < (half + h + 6)).all() for c, h in placed_boxes)
            outside = (
                center[0] - half[0] < 30
                or center[0] + half[0] > 3170
                or center[1] - half[1] < 130
                or center[1] + half[1] > 1400
            )
            cost = hits_edge + 400 * hits_node + 400 * hits_label + 400 * outside + reach / 100
            if cost < best_cost:
                best_cost, best_center = cost, center
    placed_boxes.append((best_center, half))
    label_pos[j] = best_center
label_svg = "".join(
    f'<text x="{c[0]:.1f}" y="{c[1] + 15:.1f}" text-anchor="middle" font-size="44" fill="{INK}" '
    f'stroke="{PAGE_BG}" stroke-width="10" paint-order="stroke" stroke-linejoin="round">{node_list[j]}</text>'
    for j, c in label_pos.items()
)

# Caption: explains the node encodings at legend size
caption = (
    f'<text x="1600" y="{key_y + 90}" text-anchor="middle" font-size="40" fill="{INK_SOFT}">'
    "Node size = all energy exchanged · node color = main source</text>"
)

first_series = svg.index('<g class="series')
svg = svg[:first_series] + f'<g class="edges">{edge_lines}</g><g class="labels">{label_svg}</g>' + svg[first_series:]
svg = svg.replace("</svg>", f'<g class="edge-key" font-family="monospace">{key}{caption}</g></svg>')

cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg)
