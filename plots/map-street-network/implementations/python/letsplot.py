""" anyplot.ai
map-street-network: City Street Network Map by Road Class
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_fill_manual,
    scale_size_manual,
    theme,
)
from scipy.spatial import Delaunay, cKDTree
from scipy.spatial.distance import cdist


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Line width per road class, widest first; streets share the neutral ink, so width alone carries the class
ROAD_WIDTHS = {"Primary": 2.0, "Secondary": 1.25, "Tertiary": 0.75, "Residential": 0.35}
# Area fills by semantic colour (water → blue, park → green), kept quiet by a blend into the page
AREA_COLORS = {"Water": "#4467A3", "Park": "#009E73"}
AREA_STRENGTH = 0.34


def blend(color, share):
    """The colour mixed into the page background, opaque, so legend keys match the drawn fill."""
    return "#" + "".join(
        f"{round(int(color[i : i + 2], 16) * share + int(PAGE_BG[i : i + 2], 16) * (1 - share)):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
FEATURE_ID = "Feature id"  # role: feature_id
VERTEX_ORDER = "Vertex order"  # role: vertex_order
EAST = "East (m)"  # role: x_m
NORTH = "North (m)"  # role: y_m
FEATURE_CLASS = "Feature class"  # role: feature_class

# Data: an invented city built from a fixed seed; replace this block with your own table,
# for example df = pd.read_csv("streets.csv") with one row per vertex
rng = np.random.default_rng(42)
extent = 3200.0
center = np.array([1750.0, 1900.0])
grid_dx, grid_dy = 100.0, 125.0


def ring_radius(theta):
    return 520.0 * (1 + 0.04 * np.sin(3 * theta))


def river_y(x):
    return 760.0 + 140.0 * np.sin(x / 520.0 + 0.6)


def polar(p):
    d = p - center
    return np.hypot(d[:, 0], d[:, 1]), np.arctan2(d[:, 1], d[:, 0])


def in_areas(p, paths, scale):
    """True where p lies inside any polygon, each scaled about its centroid (even-odd ray casting)."""
    hits = np.zeros(len(p), bool)
    for v in paths:
        poly = v.mean(axis=0) + (v - v.mean(axis=0)) * scale
        x1, y1 = poly[:, 0], poly[:, 1]
        x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
        px, py = p[:, :1], p[:, 1:]
        cut = ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-12) + x1)
        hits |= cut.sum(axis=1) % 2 == 1
    return hits


def crosses(a, b, c, d):
    """True for each segment a-b that properly crosses any segment c-d."""

    def orient(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])

    A, B, C, D = a[:, None], b[:, None], c[None], d[None]
    return ((orient(A, B, C) * orient(A, B, D) < -1e-6) & (orient(C, D, A) * orient(C, D, B) < -1e-6)).any(axis=1)


areas, streets = [], []

# Areas: a river across the south, a hill park in the old center, a grid-quarter park, a riverside park
xs = np.linspace(0, extent, 81)
areas.append(("Water", np.vstack([np.c_[xs, river_y(xs) + 70], np.c_[xs[::-1], river_y(xs[::-1]) - 70]])))
turn = np.linspace(0, 2 * np.pi, 40, endpoint=False)
areas.append(("Park", center + np.c_[np.cos(turn), np.sin(turn)] * 95))
areas.append(("Park", np.array([[950.0, 2525.0], [1150.0, 2525.0], [1150.0, 2775.0], [950.0, 2775.0]])))
xs_park = np.linspace(2650, 3180, 22)
areas.append(
    ("Park", np.vstack([np.c_[xs_park, river_y(xs_park) - 90], np.c_[xs_park[::-1], river_y(xs_park[::-1]) - 290]]))
)
parks = [v for c, v in areas if c == "Park"]

# Main roads: a ring road around the old center, radial main roads, an outer boulevard, an inner lane ring
ring_t = np.deg2rad(np.arange(0, 360, 5.0))
ring = center + np.c_[np.cos(ring_t), np.sin(ring_t)] * ring_radius(ring_t)[:, None]
streets += [("Primary", ring[:37]), ("Primary", np.vstack([ring[36:], ring[:1]]))]
for deg, step in [(90, grid_dy), (180, grid_dx), (45, 50), (-20, 50), (-60, 50), (-90, 50), (-135, 50)]:
    th = np.deg2rad(deg)
    unit = np.array([np.cos(th), np.sin(th)])
    r0 = ring_radius(th)
    steps = np.arange(np.ceil((r0 + step / 2) / step) * step, 2 * extent, step)
    far = center + steps[:, None] * unit
    inside = np.cumprod(np.all((far > 10) & (far < extent - 10), axis=1)).astype(bool)
    reach = far[inside]
    # Run the last radial piece on to the edge of the map
    to_edge = np.where(unit > 0, extent - reach[-1], -reach[-1]) / np.where(unit == 0, 1e-9, unit)
    edge_point = reach[-1] + unit * to_edge[to_edge > 0].min()
    streets.append(("Primary", np.vstack([center + r0 * unit, reach, edge_point])))
arc_t = np.deg2rad(np.arange(-60, 91, 5.0))
streets.append(("Secondary", center + np.c_[np.cos(arc_t), np.sin(arc_t)] * 1000.0))
lane = center + np.c_[np.cos(ring_t), np.sin(ring_t)] * 260.0
streets += [("Tertiary", lane[:37]), ("Tertiary", np.vstack([lane[36:], lane[:1]]))]
# South-east corner: cross streets from the main road beside it to the east edge, tied by a north-south street
se_unit = np.array([np.cos(np.deg2rad(-60)), np.sin(np.deg2rad(-60))])
se_rows = [(y, center + (y - center[1]) / se_unit[1] * se_unit) for y in (380.0, 230.0, 80.0)]
for y, start in se_rows:
    streets.append(("Tertiary", np.array([start, [3010.0, y], [extent, y]])))
streets.append(("Residential", np.array([[3010.0, 0.0]] + [[3010.0, y] for y, _ in se_rows[::-1]])))
major_vertices = np.unique(np.vstack([v for _, v in streets]).round(6), axis=0)
seg_a = np.vstack([v[:-1] for _, v in streets])
seg_b = np.vstack([v[1:] for _, v in streets])

# Rectangular grid quarter north-west of the ring; its edge lines are the north and west radials
gx = center[0] - grid_dx * np.arange(0, 18)
gy = center[1] + grid_dy * np.arange(0, 11)
nodes = np.stack(np.meshgrid(gx, gy), axis=-1)
flat = nodes.reshape(-1, 2)
r_node, t_node = polar(flat)
in_ring = (r_node < ring_radius(t_node) + 20).reshape(nodes.shape[:2])
ok = (~in_ring & ~in_areas(flat, parks, 0.95).reshape(nodes.shape[:2])) & (flat[:, 1] < extent - 40).reshape(
    nodes.shape[:2]
)
snap = ring[cdist(flat, ring).argmin(axis=1)].reshape(nodes.shape)
for axis, count in [(0, len(gy)), (1, len(gx))]:
    for i in range(1, count):
        line_pts = nodes[i] if axis == 0 else nodes[:, i]
        line_ok = ok[i] if axis == 0 else ok[:, i]
        line_ring = in_ring[i] if axis == 0 else in_ring[:, i]
        line_snap = snap[i] if axis == 0 else snap[:, i]
        level = "Secondary" if i % 4 == 0 else "Tertiary" if i % 2 == 0 else "Residential"
        run, has_node = [], False
        for p, good, ringed, s in zip(line_pts, line_ok, line_ring, line_snap, strict=True):
            if good:
                run.append(p)
                has_node = True
                continue
            if has_node and ringed:
                run.append(s)
            if has_node and len(run) > 1:
                streets.append((level, np.array(run)))
            run, has_node = ([s] if ringed else []), False
        if has_node and len(run) > 1:
            streets.append((level, np.array(run)))


def jittered(spacing, jitter):
    g = np.arange(spacing / 2, extent, spacing)
    p = np.stack(np.meshgrid(g, g), axis=-1).reshape(-1, 2)
    return p + rng.uniform(-jitter, jitter, p.shape) * spacing


# Irregular old center inside the ring, and looser organic suburbs outside it
old = jittered(62, 0.38)
r_old, t_old = polar(old)
old = old[(r_old < ring_radius(t_old) - 30) & (r_old > 130)]
north_side, south_side = jittered(105, 0.35), jittered(130, 0.35)
suburb = np.vstack(
    [north_side[north_side[:, 1] > river_y(north_side[:, 0])], south_side[south_side[:, 1] < river_y(south_side[:, 0])]]
)
r_sub, t_sub = polar(suburb)
suburb = suburb[
    (r_sub > ring_radius(t_sub) + 45)
    & ~((suburb[:, 0] < center[0] + 45) & (suburb[:, 1] > center[1] - 45))
    & (np.abs(suburb[:, 1] - river_y(suburb[:, 0])) > 100)
    & ~in_areas(suburb, parks, 1.12)
    & np.all((suburb > 20) & (suburb < extent - 20), axis=1)
]
loose = np.vstack([old, suburb])
dense_major = np.vstack([a + (b - a) * f for a, b in zip(seg_a, seg_b, strict=True) for f in np.linspace(0, 1, 6)])
loose = loose[cdist(loose, dense_major).min(axis=1) > 28]
pts = np.vstack([loose, major_vertices])
n_loose = len(loose)
tri = Delaunay(pts).simplices
edges = np.unique(np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [0, 2]]]), axis=1), axis=0)
edges = edges[edges[:, 0] < n_loose]
pa, pb = pts[edges[:, 0]], pts[edges[:, 1]]
mid, length = (pa + pb) / 2, np.hypot(*(pb - pa).T)
tree = cKDTree(pts)
gabriel = np.array(
    [set(hit) <= {i, j} for hit, (i, j) in zip(tree.query_ball_point(mid, length / 2 * 0.999), edges, strict=True)]
)
# Relative neighbourhood graph: no third point closer to both ends; it keeps few triangles, like real blocks
lune_empty = np.array(
    [
        all(k in (i, j) or np.hypot(*(pts[k] - pts[j])) >= d for k in hit)
        for hit, (i, j), d in zip(tree.query_ball_point(pa, length * 0.999), edges, length, strict=True)
    ]
)
r_mid, t_mid = polar(mid)
inner = r_mid < ring_radius(t_mid)
side_a, side_b = np.sign(pa[:, 1] - river_y(pa[:, 0])), np.sign(pb[:, 1] - river_y(pb[:, 0]))
keep = (
    gabriel
    & (lune_empty | (rng.random(len(edges)) < np.where(inner, 0.55, 0.3)))
    & (length < np.where(inner, 140, 260))
    & ~((mid[:, 0] < center[0]) & (mid[:, 1] > center[1]) & ~inner)
    & (side_a == side_b)
    & (np.abs(pb[:, 1] - river_y(pb[:, 0])) > 70)
    & ~in_areas(mid, parks, 1.0)
    & ~in_areas(pb, parks, 1.0)
    & (rng.random(len(edges)) > np.where(inner, 0.06, 0.08))
)
edges, pa, pb = edges[keep], pa[keep], pb[keep]
edges = edges[~crosses(pa, pb, seg_a, seg_b)]

# One network: drop streets that would dangle from a crossing, then groups that never reach a main road
while True:
    degree = np.bincount(edges.ravel(), minlength=len(pts))
    dangling = (degree[edges[:, 0]] == 1) | ((edges[:, 1] < n_loose) & (degree[edges[:, 1]] == 1))
    if not dangling.any():
        break
    edges = edges[~dangling]
group = np.arange(len(pts))
while True:
    low = np.minimum(group[edges[:, 0]], group[edges[:, 1]])
    before = group.copy()
    np.minimum.at(group, edges[:, 0], low)
    np.minimum.at(group, edges[:, 1], low)
    group = group[group]
    if (group == before).all():
        break
edges = edges[np.isin(group[edges[:, 0]], group[n_loose:])]

# Chain the loose edges into streets, continuing straight on at each crossing where one exists
incident = {}
for e, (i, j) in enumerate(edges):
    incident.setdefault(i, []).append(e)
    incident.setdefault(j, []).append(e)
used = np.zeros(len(edges), bool)
for e in rng.permutation(len(edges)):
    if used[e]:
        continue
    used[e] = True
    chain = list(edges[e])
    for _ in range(2):
        while len(chain) < 16:
            prev, tail = pts[chain[-2]], pts[chain[-1]]
            heading = (tail - prev) / np.hypot(*(tail - prev))
            options = [
                (np.dot(heading, (pts[o] - tail) / np.hypot(*(pts[o] - tail))), f, o)
                for f in incident[chain[-1]]
                if not used[f]
                for o in edges[f]
                if o != chain[-1]
            ]
            if not options or max(options)[0] < np.cos(np.deg2rad(40)):
                break
            _, f, o = max(options)
            used[f] = True
            chain.append(o)
        chain.reverse()
    path = pts[chain]
    r_path, t_path = polar(path)
    if np.all(r_path <= ring_radius(t_path) + 1):
        offsets = (path[1:] - path[:-1]) @ np.array([[0, 1], [-1, 0]]) * rng.normal(0, 0.09, (len(path) - 1, 1))
        bends = (path[1:] + path[:-1]) / 2 + offsets
        path = np.insert(path, np.arange(1, len(path)), bends, axis=0)
        level = "Residential"
    else:
        level = "Tertiary" if np.hypot(*np.diff(path, axis=0).T).sum() > 700 else "Residential"
    streets.append((level, path))

# One feature per area and per street piece of at most 30 vertices; pieces share their end vertex
features = areas + [(level, v[s : s + 30]) for level, v in streets for s in range(0, len(v) - 1, 29)]
rows = [
    (fid, k, x, y, level)
    for fid, (level, verts) in enumerate(features, start=1001)
    for k, (x, y) in enumerate(verts.round(1))
]
df = pd.DataFrame(rows, columns=[FEATURE_ID, VERTEX_ORDER, EAST, NORTH, FEATURE_CLASS])

# Plot: reads only df and the constants above
df = df.sort_values([FEATURE_ID, VERTEX_ORDER])
classes = list(dict.fromkeys(df[FEATURE_CLASS]))
area_classes = [c for c in classes if c in AREA_COLORS]
road_classes = sorted(
    (c for c in classes if c not in AREA_COLORS), key=lambda c: ROAD_WIDTHS.get(c, min(ROAD_WIDTHS.values()))
)
widths = {c: ROAD_WIDTHS.get(c, min(ROAD_WIDTHS.values())) for c in road_classes}
fills = {c: blend(AREA_COLORS.get(c, IMPRINT_PALETTE[i]), AREA_STRENGTH) for i, c in enumerate(area_classes)}

x_lo, x_hi = df[EAST].min(), df[EAST].max()
y_lo, y_hi = df[NORTH].min(), df[NORTH].max()
span = max(x_hi - x_lo, y_hi - y_lo)
magnitude = 10 ** np.floor(np.log10(span / 5))
bar_len = max(m * magnitude for m in (1, 2, 5) if m * magnitude <= span / 5)
bar_y = y_lo - 0.045 * span
bar = pd.DataFrame({"x": [x_lo], "xend": [x_lo + bar_len], "y": [bar_y], "yend": [bar_y]})
bar_ticks = pd.DataFrame(
    {
        "x": [x_lo, x_lo + bar_len],
        "xend": [x_lo, x_lo + bar_len],
        "y": [bar_y - 0.008 * span] * 2,
        "yend": [bar_y + 0.008 * span] * 2,
    }
)
bar_label = pd.DataFrame({"x": [x_lo + bar_len / 2], "y": [bar_y + 0.022 * span], "label": [f"{bar_len:,.0f} m"]})

plot = ggplot() + geom_polygon(
    aes(x=EAST, y=NORTH, group=FEATURE_ID, fill=FEATURE_CLASS),
    data=df[df[FEATURE_CLASS].isin(area_classes)],
    color="rgba(0,0,0,0)",
    size=0,
    tooltips="none",
)
for level in road_classes:
    layer = df[df[FEATURE_CLASS] == level]
    plot += geom_path(
        aes(x=EAST, y=NORTH, group=FEATURE_ID, size=FEATURE_CLASS), data=layer, color=INK, tooltips="none"
    )
    # Round joins and caps: a dot of the line's width at every vertex closes the corners
    plot += geom_point(
        aes(x=EAST, y=NORTH),
        data=layer,
        color=INK,
        size=widths[level] * 0.85,
        shape=16,
        show_legend=False,
        tooltips="none",
    )

plot = (
    plot
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=bar, color=INK, size=1.2)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=bar_ticks, color=INK, size=1.2)
    + geom_text(aes(x="x", y="y", label="label"), data=bar_label, color=INK_SOFT, size=6)
    + scale_size_manual(values=widths, limits=road_classes[::-1], name="Road class")
    + scale_fill_manual(values=fills, limits=area_classes, name="Area")
    + coord_fixed(
        ratio=1, xlim=[x_lo - 0.01 * span, x_hi + 0.01 * span], ylim=[bar_y - 0.03 * span, y_hi + 0.01 * span]
    )
    + labs(
        title="Quorlind street network · map-street-network · python · letsplot · anyplot.ai",
        subtitle="An invented observatory town, generated from a fixed random seed — no real map data",
    )
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis=element_blank(),
        plot_title=element_text(color=INK, size=13),
        plot_subtitle=element_text(color=INK_MUTED, size=10),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.4),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_title=element_text(color=INK, size=11),
        legend_text=element_text(color=INK_SOFT, size=10),
    )
)

# A one-panel grid paints the strips the fixed aspect leaves at the canvas edges
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
