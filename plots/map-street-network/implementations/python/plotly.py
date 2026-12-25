""" anyplot.ai
map-street-network: City Street Network Map by Road Class
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: water takes the blue, parks the green (semantic exception)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ROAD_WIDTH = {"primary": 5.0, "secondary": 3.4, "tertiary": 1.8, "residential": 0.8}  # px, grows with class
AREA_FILL = {"water": IMPRINT_PALETTE[2], "park": IMPRINT_PALETTE[0]}
AREA_CLASSES = ("water", "park")  # classes drawn as filled areas, the rest are streets
CLASS_LABEL = {
    "primary": "Primary road",
    "secondary": "Secondary road",
    "tertiary": "Tertiary road",
    "residential": "Residential street",
}
AREA_OPACITY = 0.32 if THEME == "light" else 0.42

# Columns: set these to your table's column names
FEATURE_ID = "Feature id"  # role: feature_id
VERTEX_ORDER = "Vertex order"  # role: vertex_order
EAST = "East (m)"  # role: x_m
NORTH = "North (m)"  # role: y_m
FEATURE_CLASS = "Feature class"  # role: feature_class

# Data: an invented market town; replace with your own table, for example df = pd.read_csv("streets.csv")
np.random.seed(7)
size = 3000.0
cx, cy = 1250.0, 1750.0
radial_deg = [0, 60, 120, 180, 240, 300]
features = []  # (class, xs, ys)


def river_y(x):
    return 650 + 120 * np.sin(x / 450 + 0.5)


parks = [(700, 2380, 240, 160), (2000, 960, 170, 100), (2560, 2520, 150, 120)]  # centre x, y, radius x, y


def is_open(x, y):
    """Land that can carry a street: not water, not a park."""
    in_park = any(((x - px) / rx) ** 2 + ((y - py) / ry) ** 2 < 1.15 for px, py, rx, ry in parks)
    return abs(y - river_y(x)) > 80 and not in_park and 0 <= x <= size and 0 <= y <= size


def add_street(cls, a, b, bend=0.0):
    (x0, y0), (x1, y1) = a, b
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if not (is_open(x0, y0) and is_open(x1, y1) and is_open(mx, my)):
        return
    if (y0 > river_y(x0)) != (y1 > river_y(x1)):
        return
    length = np.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / length, (x1 - x0) / length
    if bend:
        features.append((cls, [x0, mx + nx * bend, x1], [y0, my + ny * bend, y1]))
    else:
        features.append((cls, [x0, x1], [y0, y1]))


# River and parks
river_x = np.linspace(0, size, 61)
features.append(("water", np.r_[river_x, river_x[::-1]], np.r_[river_y(river_x) + 48, river_y(river_x[::-1]) - 48]))
for px, py, rx, ry in parks:
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    wobble = 1 + 0.07 * np.sin(3 * t + px)
    features.append(("park", px + rx * wobble * np.cos(t), py + ry * wobble * np.sin(t)))

# Ring road around the old centre: 36 vertices, radial roads leave from six of them. The path starts at 30 degrees,
# so its seam is not at the junction with the eastern main road and the ring is one solid line there
ring_t = np.deg2rad(np.arange(0, 360, 10))
ring_r = 430 + np.random.uniform(-18, 18, ring_t.size)
ring = np.c_[cx + ring_r * np.cos(ring_t), cy + ring_r * np.sin(ring_t)]
ring_path = np.roll(ring, -3, axis=0)
features.append(("secondary", np.r_[ring_path[:, 0], ring_path[0, 0]], np.r_[ring_path[:, 1], ring_path[0, 1]]))

# Old centre: an even net of short, bent lanes on jittered rings about 70 m apart; the outer lanes all end on the ring road
centre_rng = np.random.default_rng(11)
centre_rings = []
for r in [70, 140, 210, 280, 350]:
    m = max(5, round(2 * np.pi * r / 72))
    t = np.linspace(0, 2 * np.pi, m, endpoint=False) + centre_rng.uniform(0, 0.6)
    t = t + centre_rng.uniform(-0.25, 0.25, m) * (2 * np.pi / m)
    rr = r + centre_rng.uniform(-10, 10, m)
    centre_rings.append(np.c_[cx + rr * np.cos(t), cy + rr * np.sin(t)])
for i, nodes in enumerate(centre_rings):
    last = i + 1 == len(centre_rings)
    for k in range(len(nodes)):
        if centre_rng.random() > 0.08:
            add_street("residential", nodes[k], nodes[(k + 1) % len(nodes)], centre_rng.uniform(-10, 10))
    outer = ring if last else centre_rings[i + 1]
    for node in nodes:
        if last or centre_rng.random() > 0.15:
            near = outer[np.argmin(np.hypot(*(outer - node).T))]
            add_street("tertiary" if last else "residential", node, near, 8)
for node in centre_rings[0][::2]:
    add_street("tertiary", (cx, cy), node, 8)

# Suburbs: concentric lanes between the radial roads, sparse farm lanes south of the river
lattice_r = 525 + 85 * np.arange(30)
grid_x = np.arange(2160, 2960, 80)
grid_y = cy + 80 * np.arange(-8, 15)


def in_grid_quarter(x, y):
    return x > grid_x[0] - 70 and y > grid_y[0] - 60


lattice = {}
for j, r in enumerate(lattice_r):
    m = max(3, round(r * np.pi / 3 / 102))
    for s, a0 in enumerate(radial_deg):
        for i in range(m + 1):
            a = np.deg2rad(a0 + 60 * i / m)
            rj = r
            if 0 < i < m:
                a += np.deg2rad(np.random.uniform(-0.25, 0.25) * 60 / m)
                rj += np.random.uniform(-25, 25)
            lattice[(j, s, i)] = (cx + rj * np.cos(a), cy + rj * np.sin(a))
        lattice[(j, s, "m")] = m
for (j, s, i), node in [(k, v) for k, v in lattice.items() if k[2] != "m"]:
    m = lattice[(j, s, "m")]
    if in_grid_quarter(*node) or i == m:
        continue
    south = node[1] < river_y(node[0])
    keep = 0.68 if south else 0.93
    nxt = lattice[(j, s, i + 1)]
    if np.random.rand() < keep and not in_grid_quarter(*nxt):
        add_street("tertiary" if j % 4 == 2 and not south else "residential", node, nxt)
    if 0 < i and j + 1 < len(lattice_r) and np.random.rand() < keep:
        m_out = lattice[(j + 1, s, "m")]
        out = lattice[(j + 1, s, min(max(round(i * m_out / m), 1), m_out - 1))]
        if not in_grid_quarter(*out):
            add_street("residential", node, out)
    if j == 0 and 0 < i and np.random.rand() < 0.9:
        near = ring[np.argmin(np.hypot(*(ring - node).T))]
        add_street("residential", node, near)

# Grid quarter: rectangular blocks, every fourth street a tertiary road
for a, gx in enumerate(grid_x):
    for b, gy in enumerate(grid_y):
        if a + 1 < len(grid_x) and gy != cy:
            add_street("tertiary" if b % 4 == 0 else "residential", (gx, gy), (grid_x[a + 1], gy))
        if b + 1 < len(grid_y):
            add_street("tertiary" if a % 4 == 0 else "residential", (gx, gy), (gx, grid_y[b + 1]))

# The grid quarter runs on into the suburb lanes: about ten streets west and five south end on existing street vertices
used = np.array(
    sorted(
        {
            (round(float(x), 1), round(float(y), 1))
            for cls, xs, ys in features
            if cls not in AREA_CLASSES
            for x, y in zip(xs, ys, strict=True)
        }
    )
)
outside = ~((used[:, 0] > grid_x[0] - 70) & (used[:, 1] > grid_y[0] - 60))
for gy in grid_y[1:21:2]:
    start = np.array([grid_x[0], gy])
    cand = used[outside & (used[:, 0] < grid_x[0] - 40) & (np.abs(used[:, 1] - gy) < 160)]
    for target in cand[np.argsort(np.hypot(*(cand - start).T))][:4]:
        before = len(features)
        add_street("residential", tuple(start), tuple(target), 6)
        if len(features) > before:
            break
for gx in grid_x[1::2]:
    start = np.array([gx, grid_y[0]])
    cand = used[outside & (used[:, 1] < grid_y[0] - 40) & (np.abs(used[:, 0] - gx) < 160)]
    for target in cand[np.argsort(np.hypot(*(cand - start).T))][:4]:
        before = len(features)
        add_street("residential", tuple(start), tuple(target), 6)
        if len(features) > before:
            break

# Radial main roads: from the ring road through the suburbs to the edge of the map
for s, a0 in enumerate(radial_deg):
    a = np.deg2rad(a0)
    dx, dy = np.cos(a), np.sin(a)
    start = ring[np.argmin(np.abs(ring_t - a))]
    pts = [start] + [lattice[(j, s, 0)] for j in range(len(lattice_r))]
    pts = [p for p in pts if 0 <= p[0] <= size and 0 <= p[1] <= size and not (a0 == 0 and p[0] >= grid_x[0])]
    if a0 == 0:
        pts += [(gx, cy) for gx in grid_x]
    hits = [t for t in [(size - cx) / dx if dx > 1e-9 else np.inf, -cx / dx if dx < -1e-9 else np.inf] if t > 0]
    hits += [t for t in [(size - cy) / dy if dy > 1e-9 else np.inf, -cy / dy if dy < -1e-9 else np.inf] if t > 0]
    pts.append((cx + min(hits) * dx, cy + min(hits) * dy))
    pts = np.array(pts)
    features.append(("primary", pts[:, 0], pts[:, 1]))

# Keep one network: streets that do not join the largest connected group of streets are dropped
parent = {}


def find(v):
    while parent.setdefault(v, v) != v:
        parent[v] = parent[parent[v]]
        v = parent[v]
    return v


street_ids = [n for n, f in enumerate(features) if f[0] not in AREA_CLASSES]
for n in street_ids:
    keys = [(round(float(x), 1), round(float(y), 1)) for x, y in zip(features[n][1], features[n][2], strict=True)]
    for key in keys[1:]:
        parent[find(key)] = find(keys[0])
groups = {}
for n in street_ids:
    groups.setdefault(find((round(float(features[n][1][0]), 1), round(float(features[n][2][0]), 1))), []).append(n)
main_group = set(max(groups.values(), key=len))
features = [f for n, f in enumerate(features) if f[0] in AREA_CLASSES or n in main_group]

df = pd.DataFrame(
    [
        {FEATURE_ID: 1000 + n, VERTEX_ORDER: k, EAST: round(float(x), 1), NORTH: round(float(y), 1), FEATURE_CLASS: cls}
        for n, (cls, xs, ys) in enumerate(features)
        for k, (x, y) in enumerate(zip(xs, ys, strict=True))
    ]
)

# Plot: reads only df and the constants above
df = df.sort_values([FEATURE_ID, VERTEX_ORDER])
x_lo, x_hi = df[EAST].min(), df[EAST].max()
y_lo, y_hi = df[NORTH].min(), df[NORTH].max()


def with_breaks(rows):
    """One coordinate run per feature, separated by NaN so each feature is its own path."""
    parts = [np.vstack([g[[EAST, NORTH]].to_numpy(float), [np.nan, np.nan]]) for _, g in rows.groupby(FEATURE_ID)]
    return np.vstack(parts)


fig = go.Figure()
classes = list(df[FEATURE_CLASS].dropna().unique())
area_classes = [c for c in classes if c in AREA_FILL]
road_classes = sorted((c for c in classes if c not in AREA_FILL), key=lambda c: ROAD_WIDTH.get(c, 0.6))
for i, cls in enumerate(area_classes):
    xy = with_breaks(df[df[FEATURE_CLASS] == cls])
    fig.add_trace(
        go.Scatter(
            x=xy[:, 0],
            y=xy[:, 1],
            mode="lines",
            fill="toself",
            fillcolor=AREA_FILL[cls],
            opacity=AREA_OPACITY,
            line={"width": 0, "color": AREA_FILL[cls]},
            name=str(cls).capitalize(),
            legendrank=100 + i,
            hoverinfo="name",
        )
    )
for rank, cls in enumerate(road_classes):
    xy = with_breaks(df[df[FEATURE_CLASS] == cls])
    fig.add_trace(
        go.Scatter(
            x=xy[:, 0],
            y=xy[:, 1],
            mode="lines",
            line={"width": ROAD_WIDTH.get(cls, 0.6), "color": INK},
            name=CLASS_LABEL.get(cls, str(cls).capitalize()),
            legendrank=len(road_classes) - rank,
            hoverinfo="name",
            connectgaps=False,
        )
    )

# Scale bar: a round length near a fifth of the map width, in the margin under the map's right edge
span = x_hi - x_lo
step = 10 ** np.floor(np.log10(span / 5))
bar = max(f * step for f in (1, 2, 5) if f * step <= span / 5)
bar_x0, bar_x1 = x_hi - bar, x_hi
bar_y = -0.035  # paper units, just below the map
fig.add_shape(
    type="line", x0=bar_x0, x1=bar_x1, y0=bar_y, y1=bar_y, yref="paper", line={"color": INK, "width": 3}, layer="above"
)
for bx in (bar_x0, bar_x1):
    fig.add_shape(
        type="line", x0=bx, x1=bx, y0=bar_y - 0.01, y1=bar_y + 0.01, yref="paper", line={"color": INK, "width": 2}
    )
fig.add_annotation(
    x=bar_x0,
    y=bar_y,
    yref="paper",
    xshift=-6,
    text=f"{bar / 1000:g} km" if bar >= 1000 else f"{bar:g} m",
    showarrow=False,
    xanchor="right",
    yanchor="middle",
    font={"size": 11, "color": INK},
)

# Style
title = "Wheatmere, an Invented Market Town · map-street-network · python · plotly · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))
hidden_axis = {"visible": False, "showgrid": False, "zeroline": False}
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    margin={"l": 24, "r": 24, "t": 52, "b": 84},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center", "y": 0.975},
    xaxis=dict(range=[x_lo, x_hi], **hidden_axis),
    yaxis=dict(range=[y_lo, y_hi], scaleanchor="x", scaleratio=1, **hidden_axis),
    legend={
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "y": -0.07,
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_MUTED,
        "borderwidth": 0.8,
        "font": {"size": 10, "color": INK_SOFT},
        "itemwidth": 40,
    },
    hovermode="closest",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
