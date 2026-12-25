"""anyplot.ai
map-street-network: City Street Network Map by Road Class
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.spatial import Delaunay


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions; areas take a semantic member, others the next free one
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
ROAD_WIDTHS = {"residential": 3, "tertiary": 6, "secondary": 10, "primary": 16}  # px, drawn low to high
AREA_COLORS = {"water": "#4467A3", "park": "#009E73"}  # semantic: water blue, park green
PLOT_W, PLOT_H = 3120, 1649  # pixel size of pygal's plot area on this canvas, for the equal aspect
TEXT_PX = 44  # key text size

# Columns: set these to your table's column names
FEATURE_ID = "Feature"  # role: feature_id
VERTEX_ORDER = "Vertex order"  # role: vertex_order
X_M = "East (m)"  # role: x_m
Y_M = "North (m)"  # role: y_m
FEATURE_CLASS = "Class"  # role: feature_class

# Data: replace this block with your own table, for example df = pd.read_csv("streets.csv")
rng = np.random.default_rng(7)
city_w, city_h = 4000.0, 2400.0
center, ring_r = np.array([2350.0, 1650.0]), 560.0
features = []  # (class, [(x, y), ...]) per street or area


def river_y(x):
    return 760 + 130 * np.sin(x / 520 + 0.6)


def on_ring(angle):
    return tuple(center + ring_r * np.array([np.cos(angle), np.sin(angle)]))


def bent(a, b, wobble, gen=rng):
    mid = (np.asarray(a) + np.asarray(b)) / 2 + gen.normal(0, wobble, 2)
    return [tuple(a), tuple(mid), tuple(b)]


# River: a band along a meandering centre line, as a closed outline
river_x = np.linspace(0, city_w, 61)
north_bank = [(x, river_y(x) + 60) for x in river_x]
features.append(("water", north_bank + [(x, river_y(x) - 60) for x in river_x[::-1]] + [north_bank[0]]))

# Grid quarter in the north-west, with a park of three by three blocks left open
grid_x = np.arange(100, 1361, 90.0)
grid_y = np.arange(1100, 2341, 80.0)
park_box = (grid_x[5], grid_x[8], grid_y[6], grid_y[9])
inset = [(park_box[0] + 14, park_box[2] + 14), (park_box[1] - 14, park_box[2] + 14)]
inset += [(park_box[1] - 14, park_box[3] - 14), (park_box[0] + 14, park_box[3] - 14)]
features.append(("park", inset + [inset[0]]))
for i, x in enumerate(grid_x):
    for j, y in enumerate(grid_y):
        for di, dj in ((1, 0), (0, 1)):
            if i + di >= len(grid_x) or j + dj >= len(grid_y):
                continue
            x2, y2 = grid_x[i + di], grid_y[j + dj]
            if park_box[0] < (x + x2) / 2 < park_box[1] and park_box[2] < (y + y2) / 2 < park_box[3]:
                continue
            line = j if di else i
            road = "secondary" if (di and line == 4) else "tertiary" if line % 5 == 0 else "residential"
            features.append((road, [(x, y), (x2, y2)]))

# Riverside park on the north bank, east of the old centre
park_x = np.linspace(2950, 3800, 18)
riverside = [(x, river_y(x) + 85) for x in park_x] + [(x, river_y(x) + 270 + 45 * np.sin(x / 95)) for x in park_x[::-1]]
features.append(("park", riverside + [riverside[0]]))

# Old centre: about 300 short, bent lanes that share junctions and leave small blocks inside the ring road
old_rng = np.random.default_rng(11)  # its own stream, so the quarters around it keep their pattern
step = 85.0
hexes = np.array(
    [
        (center[0] + (col + 0.5 * (row % 2)) * step, center[1] + row * step * 0.866)
        for row in range(-8, 9)
        for col in range(-8, 9)
    ]
)
junctions = hexes + old_rng.normal(0, 13, hexes.shape)
junctions = junctions[np.hypot(*(junctions - center).T) < ring_r - 25]
lanes = set()
for tri in Delaunay(junctions).simplices:
    for u, v in ((0, 1), (1, 2), (0, 2)):
        a_i, b_i = sorted((tri[u], tri[v]))
        lanes.add((a_i, b_i))
for a_i, b_i in sorted(lanes):
    length = np.hypot(*(junctions[a_i] - junctions[b_i]))
    if 40 <= length <= 120 and old_rng.random() < 0.72:
        features.append(("residential", bent(junctions[a_i], junctions[b_i], 7, old_rng)))

# Fringe: a later, irregular growth of short streets between jittered nodes
lattice = np.array([(x, y) for x in np.arange(1480, 3961, 115.0) for y in np.arange(1040, 2361, 115.0)])
fringe = lattice + rng.normal(0, 22, lattice.shape)
dist = np.hypot(*(fringe - center).T)
in_park = (fringe[:, 0] > 2900) & (fringe[:, 0] < 3850) & (fringe[:, 1] < river_y(fringe[:, 0]) + 330)
keep = (dist > ring_r + 70) & (fringe[:, 1] > river_y(fringe[:, 0]) + 130) & ~in_park
fringe, dist = fringe[keep], dist[keep]
for n, p in enumerate(fringe):
    gaps = np.hypot(*(fringe - p).T)
    for m in np.nonzero((gaps > 0) & (gaps < 160))[0]:
        if m > n and rng.random() < 0.8:
            features.append(("residential", bent(p, fringe[m], 12)))

# Short streets that lead the rows of the grid quarter on into the fringe east of it
for row, y in enumerate(grid_y[::3]):
    edge = np.array([grid_x[-1], y])
    target = fringe[np.argmin(np.hypot(*(fringe - edge).T))]
    features.append(("tertiary" if row % 2 == 0 else "residential", bent(edge, target, 8)))

# Ring road, with a vertex at every junction so the streets meet it without gaps
outer = junctions[np.hypot(*(junctions - center).T) > ring_r - 110][::2]
touching = fringe[dist < ring_r + 190]
radial_angles = np.radians([22, 80, 150, 186, 250, 292, 335])
spokes_in = np.arctan2(outer[:, 1] - center[1], outer[:, 0] - center[0])
spokes_out = np.arctan2(touching[:, 1] - center[1], touching[:, 0] - center[0])
ring_angles = np.sort(
    np.concatenate(
        [np.linspace(0, 2 * np.pi, 49)[:-1], spokes_in % (2 * np.pi), spokes_out % (2 * np.pi), radial_angles]
    )
)
ring_angles = np.append(ring_angles, ring_angles[0] + 2 * np.pi)
cuts = np.searchsorted(ring_angles, np.sort(radial_angles))  # one arc between each pair of radial roads
for lo, hi in zip(cuts, np.append(cuts[1:], cuts[0] + len(ring_angles) - 1), strict=True):
    arc = np.concatenate([ring_angles, ring_angles[1:] + 2 * np.pi])[lo : hi + 1]
    features.append(("primary", [on_ring(a) for a in arc]))
features += [("tertiary", bent(p, on_ring(a), 10)) for a, p in zip(spokes_in, outer, strict=True)]
features += [("residential", bent(on_ring(a), p, 10)) for a, p in zip(spokes_out, touching, strict=True)]

# South bank: a grid turned 28 degrees, with one secondary avenue
turn = np.radians(28)
axis_u, axis_v = np.array([np.cos(turn), np.sin(turn)]), np.array([-np.sin(turn), np.cos(turn)])
south = {}
for i in range(-25, 45):
    for j in range(-30, 30):
        p = np.array([1800.0, -500.0]) + i * 120 * axis_u + j * 120 * axis_v
        if 40 < p[0] < city_w - 40 and 40 < p[1] < river_y(p[0]) - 130:
            south[(i, j)] = p
for (i, j), p in south.items():
    for di, dj in ((1, 0), (0, 1)):
        if (i + di, j + dj) in south:
            road = "secondary" if (dj and i == 6) else "tertiary" if (di and j % 4 == 0) else "residential"
            features.append((road, [tuple(p), tuple(south[(i + di, j + dj)])]))

# Radial main roads from the ring road to the edge of the map; the southern ones bridge the river
for a in radial_angles:
    reach = np.arange(0, 3600, 150.0)
    path = [np.array(on_ring(a)) + r * np.array([np.cos(a + 1.2e-4 * r), np.sin(a + 1.2e-4 * r)]) for r in reach]
    features.append(("primary", [tuple(p) for p in path if 0 <= p[0] <= city_w and 0 <= p[1] <= city_h]))

df = pd.DataFrame(
    [
        {FEATURE_ID: 1000 + fid, VERTEX_ORDER: order, X_M: round(x, 1), Y_M: round(y, 1), FEATURE_CLASS: kind}
        for fid, (kind, points) in enumerate(features)
        for order, (x, y) in enumerate(points)
    ]
)

# Plot: reads only df and the constants above
ordered = df.sort_values([FEATURE_ID, VERTEX_ORDER])
x_lo, x_hi = ordered[X_M].min(), ordered[X_M].max()
y_lo, y_hi = ordered[Y_M].min(), ordered[Y_M].max()
meters_per_px = max((y_hi - y_lo) * 1.04 / PLOT_H, (x_hi - x_lo) * 1.16 / PLOT_W)  # one scale on both axes
view_y = ((y_lo + y_hi - meters_per_px * PLOT_H) / 2, (y_lo + y_hi + meters_per_px * PLOT_H) / 2)
view_x = (x_lo - 0.02 * (y_hi - y_lo), x_lo - 0.02 * (y_hi - y_lo) + meters_per_px * PLOT_W)

classes = list(dict.fromkeys(ordered[FEATURE_CLASS].dropna()))
area_classes = [c for c in classes if c in AREA_COLORS]
road_classes = sorted((c for c in classes if c not in AREA_COLORS), key=lambda c: ROAD_WIDTHS.get(c, 0))
spare = iter(c for c in IMPRINT_PALETTE if c not in AREA_COLORS.values())
area_color = {c: AREA_COLORS.get(c) or next(spare) for c in area_classes}
road_width = {c: ROAD_WIDTHS.get(c, min(ROAD_WIDTHS.values())) for c in road_classes}
no_stroke = {"width": "0"}  # a filled area shows no outline, nor the edge pygal closes it with

series = []  # (title, points, color, fill, stroke), drawn in order: areas, then roads from low to high class
for area in area_classes:
    for _, outline in ordered[ordered[FEATURE_CLASS] == area].groupby(FEATURE_ID, sort=False):
        outline_points = list(zip(outline[X_M], outline[Y_M], strict=True))
        series.append((area.title(), outline_points, area_color[area], True, no_stroke))
for road in road_classes:
    points = []
    for _, street in ordered[ordered[FEATURE_CLASS] == road].groupby(FEATURE_ID, sort=False):
        points += list(zip(street[X_M], street[Y_M], strict=True)) + [(None, None)]
    stroke = {"width": road_width[road], "linecap": "round", "linejoin": "round"}
    series.append((road.title(), points, INK, False, stroke))

# Key and scale bar in the free band east of the map
key_x = x_hi + 0.04 * (view_x[1] - x_hi)
key_len = 0.30 * (view_x[1] - x_hi)
row_h = (y_hi - y_lo) / 10
label_dx = label_dy = TEXT_PX * meters_per_px  # pygal writes a label one font size right of and below its point
labels = []
key_rows = [(c, True) for c in area_classes] + [(c, False) for c in road_classes[::-1]]
for row, (name, is_area) in enumerate(key_rows):
    ky = y_hi - (row + 0.5) * row_h
    if is_area:
        half = 0.22 * row_h
        swatch = [(key_x, ky - half), (key_x + key_len, ky - half), (key_x + key_len, ky + half), (key_x, ky + half)]
        series.append((f"{name.title()} (key)", swatch + [swatch[0]], area_color[name], True, no_stroke))
    else:
        stroke = {"width": road_width[name], "linecap": "round"}
        series.append((f"{name.title()} (key)", [(key_x, ky), (key_x + key_len, ky)], INK, False, stroke))
    labels.append({"value": (key_x + key_len, ky + label_dy), "label": name.title()})

bar_m = 10 ** np.floor(np.log10(x_hi - x_lo)) / 2
bar_y, tick = y_lo + 1.4 * row_h, 0.15 * row_h
bar = [(key_x, bar_y + tick), (key_x, bar_y), (key_x + bar_m, bar_y), (key_x + bar_m, bar_y + tick)]
series.append(("Scale bar", bar, INK_SOFT, False, {"width": 5, "linejoin": "round"}))
bar_text = f"{bar_m / 1000:g} km" if bar_m >= 1000 else f"{bar_m:g} m"
labels.append({"value": (key_x - label_dx, bar_y + 0.5 * row_h + label_dy), "label": bar_text})
labels.append({"value": (key_x - label_dx, y_lo + 0.3 * row_h + label_dy), "label": "Invented city"})

title = "Invented City Streets · map-street-network · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(color for _, _, color, _, _ in series) + (INK_SOFT,),
    value_colors=(INK,) * (len(series) + 1),  # key text in ink, not pygal's black-or-white pick
    title_font_size=round(66 * min(1.0, 67 / len(title))),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=TEXT_PX,
    value_label_font_size=TEXT_PX,
    opacity=".5",
    opacity_hover=".6",
    dot_opacity="0",  # the key labels ride on invisible dots
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width="inherit",  # each series' own stroke_style width reaches its lines
    stroke_width_hover="inherit",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_dots=False,
    allow_interruptions=True,
    xrange=view_x,
    range=view_y,
    zero=view_y[0],
    print_labels=True,
    margin=40,
)
for name, points, _, fill, stroke in series:
    chart.add(name, points, fill=fill, stroke_style=stroke)
chart.add("Key labels", labels, stroke=False, show_dots=True, dots_size=0.01)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
