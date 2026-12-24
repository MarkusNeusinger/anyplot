""" anyplot.ai
map-street-network: City Street Network Map by Road Class
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_polygon,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_fill_manual,
    scale_size_manual,
    theme,
    theme_void,
)
from scipy import spatial


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ROAD_CLASSES = ["primary", "secondary", "tertiary", "residential"]  # widest first
ROAD_WIDTH = {"primary": 1.7, "secondary": 1.15, "tertiary": 0.7, "residential": 0.32}
AREA_COLORS = {"water": IMPRINT_PALETTE[2], "park": IMPRINT_PALETTE[0]}  # semantic: water → blue, grass → green
AREA_ALPHA = 0.32 if THEME == "light" else 0.45  # quiet fills that still read on the dark page

# Columns: set these to your table's column names
FEATURE_ID = "Feature ID"  # role: feature_id
VERTEX_ORDER = "Vertex order"  # role: vertex_order
EAST = "East (m)"  # role: x_m
NORTH = "North (m)"  # role: y_m
FEATURE_CLASS = "Feature class"  # role: feature_class

# Data: replace this block with your own table, for example df = pd.read_csv("streets.csv")
# An invented city of 3 km x 3 km: an old center inside a ring road, radial main roads,
# a rectangular grid quarter, a river with two bridges and an avenue, and three parks.
rng = np.random.default_rng(42)
SIZE = 3000.0
center = np.array([1100.0, 1900.0])
ring_r = 520.0
grid_x = np.arange(1950.0, 2951.0, 100.0)
grid_y = np.arange(1200.0, 2901.0, 100.0)
grid_park = (2350.0, 2650.0, 2300.0, 2600.0)
park_ellipses = [(450.0, 2600.0, 260.0, 170.0), (1300.0, 420.0, 300.0, 150.0)]
river_half_width = 70.0


def river_y(x):
    return 760 + 110 * np.sin(2 * np.pi * x / 2600 + 0.6) + 45 * np.sin(2 * np.pi * x / 900)


def blocked(xy, margin=0.0):
    """True where a point lies in the river or a park, with an extra margin in meters."""
    x, y = xy[..., 0], xy[..., 1]
    hit = np.abs(y - river_y(x)) < river_half_width + margin
    for cx, cy, ax, ay in park_ellipses:
        hit |= ((x - cx) / (ax + margin)) ** 2 + ((y - cy) / (ay + margin)) ** 2 < 1
    x0, x1, y0, y1 = grid_park
    return hit | ((x > x0 - margin) & (x < x1 + margin) & (y > y0 - margin) & (y < y1 + margin))


nodes = []


def add_nodes(xy):
    nodes.extend(map(tuple, xy))
    return list(range(len(nodes) - len(xy), len(nodes)))


lines = []  # forced streets: (class, node ids)

# Ring road around the old center
theta = np.arange(36) * 2 * np.pi / 36
radius = ring_r * (1 + 0.03 * np.sin(3 * theta + 0.5))
ring_xy = center + radius[:, None] * np.column_stack([np.cos(theta), np.sin(theta)])
ring_ids = add_nodes(ring_xy)
lines.append(("secondary", ring_ids + [ring_ids[0]]))

# Grid quarter, with one block of parkland left open
grid_id = {}
for gx in grid_x:
    for gy in grid_y:
        if not (grid_park[0] < gx < grid_park[1] and grid_park[2] < gy < grid_park[3]):
            grid_id[(gx, gy)] = add_nodes([(gx, gy)])[0]

# Avenue: the grid column at x = 2850 continues south over the river
avenue_x = grid_x[-2]
avenue_south = add_nodes([(avenue_x, gy) for gy in np.arange(0.0, grid_y[0], 100.0)])

for i, gx in enumerate(grid_x):
    run = []
    for gy in list(grid_y) + [None]:
        if gy is not None and (gx, gy) in grid_id:
            run.append(grid_id[(gx, gy)])
            continue
        if len(run) > 1:
            road = "secondary" if gx == avenue_x else ("tertiary" if i % 4 == 0 else "residential")
            lines.append((road, (avenue_south if gx == avenue_x and run[0] == grid_id[(gx, grid_y[0])] else []) + run))
        run = []
for j, gy in enumerate(grid_y):
    if gy == center[1]:
        continue  # this row is the eastern radial road
    run = []
    for gx in list(grid_x) + [None]:
        if gx is not None and (gx, gy) in grid_id:
            run.append(grid_id[(gx, gy)])
            continue
        if len(run) > 1:
            lines.append(("tertiary" if j % 4 == 0 else "residential", run))
        run = []

# Radial main roads from the ring to the edge of the map; two of them cross the river
east_link = add_nodes([(ring_xy[0, 0] + f * (grid_x[0] - ring_xy[0, 0]), center[1]) for f in (1 / 3, 2 / 3)])
lines.append(("primary", [ring_ids[0]] + east_link + [grid_id[(gx, center[1])] for gx in grid_x]))
for k, idx in enumerate([7, 13, 18, 21, 25, 30]):
    start = ring_xy[idx]
    u = np.array([np.cos(theta[idx]), np.sin(theta[idx])])
    exits = [(b - start[d]) / u[d] for d in (0, 1) for b in (0.0, SIZE) if abs(u[d]) > 1e-9]
    length = min(t for t in exits if t > 0)
    t = np.linspace(0, length, int(np.ceil(length / 110)) + 1)[1:]
    bend = 40 * np.sin(np.pi * t / length) * (1 if k % 2 else -1)
    pts = start + t[:, None] * u + bend[:, None] * np.array([-u[1], u[0]])
    lines.append(("primary", [ring_ids[idx]] + add_nodes(pts)))

forced = {tuple(sorted(e)) for _, ids in lines for e in zip(ids[:-1], ids[1:], strict=False)}
forced_xy = np.array(nodes)
forced_seg = np.array([[forced_xy[a], forced_xy[b]] for a, b in forced])
main_ids = [ids for road, ids in lines if road in ("primary", "secondary")]
main_dense = np.vstack(
    [np.linspace(forced_xy[a], forced_xy[b], 12) for ids in main_ids for a, b in zip(ids[:-1], ids[1:], strict=False)]
)

# Old center: short, irregular streets between scattered junctions
center_pts = []
while len(center_pts) < 95:
    p = center + rng.uniform(-ring_r, ring_r, 2)
    if np.linalg.norm(p - center) < ring_r - 45 and all(np.linalg.norm(p - q) > 62 for q in center_pts):
        center_pts.append(p)
center_ids = set(add_nodes(np.array(center_pts)))

# Outer districts: a loosely jittered lattice of junctions
lattice = np.arange(0.0, SIZE + 1, 100.0)
outer = np.array([(x, y) for x in lattice for y in lattice]) + rng.uniform(-27, 27, (lattice.size**2, 2))
outer = np.clip(outer, 0, SIZE)  # junctions on the frame let streets run off the map
outer = outer[np.linalg.norm(outer - center, axis=1) > ring_r * 1.03 + 55]
outer = outer[~((outer[:, 0] > grid_x[0] - 55) & (outer[:, 1] > grid_y[0] - 55))]
outer = outer[~blocked(outer, margin=35)]
outer = outer[np.linalg.norm(outer[:, None] - main_dense[None], axis=2).min(1) > 45]
add_nodes(outer)

# Junctions are joined by a Delaunay mesh; dropping each triangle's longest edge leaves blocks
xy = np.array(nodes)
tri = spatial.Delaunay(xy)
cand, longest = set(), set()
for s in tri.simplices:
    edges = [tuple(sorted((s[a], s[b]))) for a, b in ((0, 1), (1, 2), (0, 2))]
    cand.update(edges)
    longest.add(max(edges, key=lambda e: np.linalg.norm(xy[e[0]] - xy[e[1]])))
grid_set, ring_set = set(grid_id.values()), set(ring_ids)
cand = [
    e
    for e in cand - forced - longest
    if not ({e[0], e[1]} <= grid_set or {e[0], e[1]} <= ring_set)
    and np.linalg.norm(xy[e[0]] - xy[e[1]]) < 240
    and not ((xy[list(e)] % SIZE == 0).all(0)).any()  # no street along the frame itself
]
cand = np.array(cand)
p, q = xy[cand[:, 0]][:, None], xy[cand[:, 1]][:, None]
a, b = forced_seg[None, :, 0], forced_seg[None, :, 1]


def orient(o, s, t):
    return (s[..., 0] - o[..., 0]) * (t[..., 1] - o[..., 1]) - (s[..., 1] - o[..., 1]) * (t[..., 0] - o[..., 0])


crossing = ((orient(p, q, a) * orient(p, q, b) < 0) & (orient(a, b, p) * orient(a, b, q) < 0)).any(1)
samples = xy[cand[:, 0]][:, None] + np.linspace(0, 1, 9)[None, :, None] * (xy[cand[:, 1]] - xy[cand[:, 0]])[:, None]
free = cand[~crossing & ~blocked(samples).any(1)]

# A few tertiary streets: shortest routes through the mesh between distant junctions
lengths = np.linalg.norm(xy[free[:, 0]] - xy[free[:, 1]], axis=1)
weights = np.full((len(xy), len(xy)), np.inf)
weights[free[:, 0], free[:, 1]] = weights[free[:, 1], free[:, 0]] = lengths
meshed = np.unique(free)
ends = [
    (ring_xy[5], ring_xy[23]),
    (ring_xy[15], ring_xy[33]),
    ((30, 2480), (1830, 2860)),
    ((30, 1180), (620, 2970)),
    ((30, 420), (2760, 300)),
    ((1650, 1120), (2760, 1080)),
]
tertiary_edges = set()
for s_xy, t_xy in ends:
    s, t = (meshed[np.linalg.norm(xy[meshed] - np.asarray(e), axis=1).argmin()] for e in (s_xy, t_xy))
    dist, pred, done = np.full(len(xy), np.inf), np.full(len(xy), -1), np.zeros(len(xy), bool)
    dist[s] = 0
    while not done[t] and np.isfinite(np.where(done, np.inf, dist).min()):  # Dijkstra
        u = np.where(done, np.inf, dist).argmin()
        done[u] = True
        better = dist[u] + weights[u] < dist
        dist[better], pred[better] = dist[u] + weights[u][better], u
    route = [t]
    while route[-1] != s and pred[route[-1]] >= 0:
        route.append(pred[route[-1]])
    if route[-1] == s:
        lines.append(("tertiary", route[::-1]))
        tertiary_edges |= {tuple(sorted(e)) for e in zip(route[:-1], route[1:], strict=False)}

# Residential streets: chain the remaining mesh edges where they run on nearly straight
pool = {tuple(e) for e in map(tuple, free)} - tertiary_edges
at_node = {}
for e in pool:
    for n in e:
        at_node.setdefault(n, set()).add(e)


def heading(u, v):
    d = xy[v] - xy[u]
    return d / np.linalg.norm(d)


for e in sorted(pool):
    if e not in pool:
        continue
    pool.discard(e)
    chain = list(e)
    for _ in range(2):
        while len(chain) < 12:
            nxt = [f for f in at_node[chain[-1]] if f in pool]
            if not nxt:
                break
            f = max(nxt, key=lambda f: heading(chain[-1], f[0] + f[1] - chain[-1]) @ heading(chain[-2], chain[-1]))
            if heading(chain[-1], f[0] + f[1] - chain[-1]) @ heading(chain[-2], chain[-1]) < 0.8:
                break
            pool.discard(f)
            chain.append(f[0] + f[1] - chain[-1])
        chain.reverse()
    lines.append(("residential", chain))

# Streets inside the old center bend between their junctions
rows = []
for fid, (road, ids) in enumerate(lines, start=1001):
    pts = [xy[ids[0]]]
    for u, v in zip(ids[:-1], ids[1:], strict=False):
        if u in center_ids or v in center_ids:
            d = xy[v] - xy[u]
            pts.append((xy[u] + xy[v]) / 2 + rng.uniform(-0.14, 0.14) * np.array([-d[1], d[0]]))
        pts.append(xy[v])
    rows += [(fid, order, x, y, road) for order, (x, y) in enumerate(pts, start=1)]

# Areas: the river between its two banks, the parks as outlines
bank_x = np.linspace(0, SIZE, 80)
areas = [
    (
        "water",
        np.r_[
            np.c_[bank_x, river_y(bank_x) + river_half_width], np.c_[bank_x, river_y(bank_x) - river_half_width][::-1]
        ],
    )
]
for cx, cy, ax, ay in park_ellipses:
    ang = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    areas.append(("park", np.c_[cx + ax * np.cos(ang) * (1 + 0.06 * np.sin(3 * ang)), cy + ay * np.sin(ang)]))
x0, x1, y0, y1 = grid_park
areas.append(("park", np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])))
for fid, (area, outline) in enumerate(areas, start=1):
    rows += [(fid, order, x, y, area) for order, (x, y) in enumerate(outline, start=1)]

df = pd.DataFrame(rows, columns=[FEATURE_ID, VERTEX_ORDER, EAST, NORTH, FEATURE_CLASS])

# Plot: reads only df and the constants above
df = df.sort_values([FEATURE_ID, VERTEX_ORDER])
present = set(df[FEATURE_CLASS])
roads = df[df[FEATURE_CLASS].isin(ROAD_CLASSES)]
area_rows = df[df[FEATURE_CLASS].isin(AREA_COLORS)]
road_limits = [c for c in ROAD_CLASSES if c in present]
area_limits = [c for c in AREA_COLORS if c in present]

x_min, x_max = df[EAST].min(), df[EAST].max()
y_min, y_max = df[NORTH].min(), df[NORTH].max()
span = max(x_max - x_min, y_max - y_min)
magnitude = 10 ** np.floor(np.log10(span / 6))
bar = magnitude * min((1, 2, 5, 10), key=lambda m: abs(m * magnitude - span / 6))
bar_y = y_min - 0.035 * span
bar_label = f"{bar / 1000:g} km" if bar >= 1000 else f"{bar:g} m"

plot = ggplot() + geom_polygon(
    area_rows, aes(x=EAST, y=NORTH, group=FEATURE_ID, fill=FEATURE_CLASS), alpha=AREA_ALPHA, color="none"
)
for road in road_limits[::-1]:  # residential first, so wider classes are drawn on top
    plot += geom_path(
        roads[roads[FEATURE_CLASS] == road],
        aes(x=EAST, y=NORTH, group=FEATURE_ID, size=FEATURE_CLASS),
        color=INK,
        lineend="round",
        linejoin="round",
    )

plot = (
    plot
    + annotate("segment", x=x_min, xend=x_min + bar, y=bar_y, yend=bar_y, color=INK, size=1.2)
    + annotate("segment", x=x_min, xend=x_min, y=bar_y - 0.008 * span, yend=bar_y + 0.008 * span, color=INK, size=0.8)
    + annotate(
        "segment",
        x=x_min + bar,
        xend=x_min + bar,
        y=bar_y - 0.008 * span,
        yend=bar_y + 0.008 * span,
        color=INK,
        size=0.8,
    )
    + annotate(
        "text", x=x_min + bar + 0.015 * span, y=bar_y, label=bar_label, ha="left", va="center", size=9, color=INK
    )
    + annotate(
        "text",
        x=x_max,
        y=bar_y,
        label="Invented city, generated from a fixed random seed",
        ha="right",
        va="center",
        size=8,
        color=INK_SOFT,
        fontstyle="italic",
    )
    + scale_size_manual(values=ROAD_WIDTH, limits=road_limits, labels=[c.capitalize() for c in road_limits])
    + scale_fill_manual(values=AREA_COLORS, limits=area_limits, labels=[c.capitalize() for c in area_limits])
    + guides(
        size=guide_legend(title="Road class", order=1, override_aes={"color": INK}),
        fill=guide_legend(title="Area", order=2),
    )
    + coord_fixed(ratio=1, xlim=(x_min, x_max), ylim=(bar_y - 0.02 * span, y_max), expand=False)
    + labs(title="map-street-network · python · plotnine · anyplot.ai")
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        plot_title=element_text(size=12, color=INK, ha="center", margin={"b": 8}),
        legend_position="bottom",
        legend_direction="horizontal",
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key_width=15,
        legend_key_spacing_x=4,
        plot_margin=0.03,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
