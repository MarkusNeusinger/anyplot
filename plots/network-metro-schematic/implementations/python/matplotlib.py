""" anyplot.ai
network-metro-schematic: Schematic Metro Map with Lines and Interchanges
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per line in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LINE_WIDTH = 4.5  # stroke width of a line (pt)
TRACK_GAP = 1.3  # centre distance of parallel strokes on shared track, in stroke widths
LABEL_SIZE = 7.5  # station names (pt)
TWO_LINE = {"Electrolyser Hubs"}  # names set on two lines, so they stay clear of the strokes beside their station
DIRECTIONS = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)]  # label sides, preferred first


def unit(v):
    """Unit vector of v; a zero vector stays zero."""
    norm = np.hypot(*v)
    return np.asarray(v, dtype=float) / norm if norm else np.zeros(2)


# Columns: set these to your table's column names
TRACK = "Transition track"  # role: line
STOP_ORDER = "Stop order"  # role: stop_order
MILESTONE = "Milestone"  # role: station
GRID_X = "Grid x"  # role: x
GRID_Y = "Grid y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("network.csv")
# A net-zero roadmap drawn as a metro map: each track is a sector, each stop a milestone,
# and an empty milestone is a bend point between two stops.
tracks = {
    "Power": [
        ("Coal Exit Plan", 0, 6),
        ("Solar Auctions", 3, 6),
        ("Grid Expansion", 6, 6),
        ("Battery Storage", 9, 6),
        ("Carbon Pricing", 12, 6),
        ("Offshore Wind", 15, 6),
        ("", 16, 6),
        ("Interconnectors", 18, 8),
        ("Clean Power 2035", 21, 8),
    ],
    "Transport": [
        ("Fuel Standards", 7, 10),
        ("Low-Emission Zones", 10, 10),
        ("EV Charging Network", 12, 8),
        ("Carbon Pricing", 12, 6),
        ("Rail Electrification", 12, 4),
        ("Hydrogen Depots", 12, 2),
        ("Zero-Emission Freight", 12, 0),
    ],
    "Buildings": [
        ("Building Codes", 3, 4),
        ("Waste Heat Recovery", 5, 2),
        ("District Heating", 8, 2),
        ("Heat Pump Rollout", 10, 4),
        ("Carbon Pricing", 12, 6),
        ("Smart Meters", 14, 8),
        ("Net-Zero Buildings", 16, 10),
    ],
    "Industry": [
        ("Energy Audits", 2, 2),
        ("Waste Heat Recovery", 5, 2),
        ("District Heating", 8, 2),
        ("Electrolyser Hubs", 10, 2),
        ("Hydrogen Depots", 12, 2),
        ("Green Steel", 15, 2),
        ("Carbon Capture", 18, 2),
        ("Net-Zero Industry", 21, 2),
    ],
}
df = pd.DataFrame(
    [
        {TRACK: track, STOP_ORDER: order, MILESTONE: name, GRID_X: x, GRID_Y: y}
        for track, stops in tracks.items()
        for order, (name, x, y) in enumerate(stops, start=1)
    ]
)

# Plot: reads only df and the constants above
stops = df.dropna(subset=[GRID_X, GRID_Y])
lines = list(pd.unique(stops[TRACK]))
colors = {line: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, line in enumerate(lines)}
paths = {
    line: rows.sort_values(STOP_ORDER)[[GRID_X, GRID_Y]].to_numpy(dtype=float)
    for line, rows in stops.groupby(TRACK, sort=False)
}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.02, top=0.92)
coords = stops[[GRID_X, GRID_Y]].to_numpy(dtype=float)
pad = max(np.ptp(coords, axis=0).max(), 1.0) * 0.06
low, high = coords.min(axis=0) - pad, coords.max(axis=0) + pad
centre = (low + high) / 2
box_ratio = ax.bbox.width / ax.bbox.height
half = np.maximum((high - low) / 2, np.array([(high - low)[1] * box_ratio, (high - low)[0] / box_ratio]) / 2)
xlo, ylo = centre - half
xhi, yhi = centre + half
ax.set_xlim(xlo, xhi)
ax.set_ylim(ylo, yhi)
ax.set_aspect("equal")
ax.set_axis_off()
pt = fig.dpi / 72 * (xhi - xlo) / ax.bbox.width  # one point in data units
gap = LINE_WIDTH * TRACK_GAP * pt

# Shared track: every line on a segment gets its own slot at right angles to it
segment_lines = {}
for line, path in paths.items():
    for a, b in zip(path[:-1], path[1:], strict=False):
        segment_lines.setdefault(tuple(sorted((tuple(a), tuple(b)))), []).append(line)

positions = {}  # station point -> where each stroke passes it
neighbors = {}  # station point -> unit vectors towards the next points on every line
obstacles = []
for line, path in paths.items():
    verts = [path[0]] if len(path) == 1 else []
    for a, b in zip(path[:-1], path[1:], strict=False):
        key = tuple(sorted((tuple(a), tuple(b))))
        users = segment_lines[key]
        start, end = np.array(key)
        shift = (users.index(line) - (len(users) - 1) / 2) * gap * unit((start[1] - end[1], end[0] - start[0]))
        verts += [a + shift, b + shift]
        positions.setdefault(tuple(a), []).append(a + shift)
        positions.setdefault(tuple(b), []).append(b + shift)
        neighbors.setdefault(tuple(a), []).append(unit(b - a))
        neighbors.setdefault(tuple(b), []).append(unit(a - b))
        steps = max(int(np.hypot(*(b - a)) / (2 * pt)), 2)
        obstacles.append(np.linspace(a + shift, b + shift, steps))
    verts = np.array(verts)
    ax.plot(
        verts[:, 0],
        verts[:, 1],
        color=colors[line],
        linewidth=LINE_WIDTH,
        solid_joinstyle="round",
        solid_capstyle="butt",
        zorder=2,
    )
obstacles = np.vstack(obstacles) if obstacles else np.empty((0, 2))

# Stations: a station on more than one line is an interchange
named = stops[stops[MILESTONE].fillna("").astype(str).str.strip() != ""]
station_lines = named.groupby(MILESTONE, sort=False)[TRACK].unique()
station_xy = named.groupby(MILESTONE, sort=False)[[GRID_X, GRID_Y]].first()
order = sorted(station_lines.index, key=lambda name: -len(station_lines[name]))

# Interchange: one capsule filled with the page colour, outlined in ink, across all its strokes
ring = LINE_WIDTH * 2.1
reach = {}  # station -> distance from its point to the edge of its symbol
for name in order:
    point = tuple(station_xy.loc[name].to_numpy(dtype=float))
    if len(station_lines[name]) < 2:
        reach[name] = LINE_WIDTH * 1.3 * pt
        continue
    spots = np.array(positions.get(point, [np.array(point)]))
    far = np.linalg.norm(spots[:, None] - spots[None], axis=2)
    i, j = np.unravel_index(far.argmax(), far.shape)
    ends = spots[[i, j]]
    for color, size, z in ((INK, ring + 2.4, 4), (PAGE_BG, ring, 5)):
        ax.plot(
            ends[:, 0],
            ends[:, 1],
            color=color,
            linewidth=size,
            marker="o",
            markersize=size,
            markeredgewidth=0,
            solid_capstyle="round",
            zorder=z,
        )
    reach[name] = far.max() / 2 + (ring / 2 + 1.2) * pt
    obstacles = np.vstack([obstacles, np.linspace(ends[0], ends[1], max(int(far.max() / pt), 2))])


# A label box is blocked when it leaves the axes, covers a stroke or touches another label
def blocked(box, points, boxes, others=()):
    x0, y0, x1, y1 = box
    outside = x0 < xlo or x1 > xhi or y0 < ylo or y1 > yhi
    # a name that starts directly above or below another interchange symbol reads as that station's name
    tall = (y1 - y0) * 1.5
    outside = outside or any(x0 < ox < x1 and y0 - tall < oy < y1 + tall for ox, oy in others)
    on_line = np.any((points[:, 0] > x0) & (points[:, 0] < x1) & (points[:, 1] > y0) & (points[:, 1] < y1))
    on_label = any(x0 < b[2] and b[0] < x1 and y0 < b[3] and b[1] < y1 for b in boxes)
    return outside or on_line or on_label


# Legend: lines and the interchange symbol, in the first corner that stays clear of the network
renderer = fig.canvas.get_renderer()
to_data = ax.transData.inverted()
handles = [Line2D([], [], color=colors[line], linewidth=LINE_WIDTH, label=line) for line in lines]
handles.append(
    Line2D(
        [],
        [],
        linestyle="none",
        marker="o",
        markersize=ring,
        markerfacecolor=PAGE_BG,
        markeredgecolor=INK,
        markeredgewidth=1.2,
        label="Interchange",
    )
)
for corner in ("upper left", "upper right", "lower right", "lower left"):
    legend = ax.legend(
        handles=handles,
        title=TRACK,
        loc=corner,
        fontsize=8,
        title_fontsize=8,
        frameon=True,
        facecolor=ELEVATED_BG,
        edgecolor=INK_SOFT,
        labelcolor=INK_SOFT,
        borderpad=0.8,
        handlelength=2.4,
    )
    legend.get_title().set_color(INK)
    legend_box = legend.get_window_extent(renderer).transformed(to_data).extents
    if not blocked(legend_box, obstacles, []):
        break
boxes = [legend_box]

# Station names beside their stations, on the side with the most room
margin = 1.5 * pt
for name in order:
    point = station_xy.loc[name].to_numpy(dtype=float)
    incident = neighbors.get(tuple(point), [])
    clearance = [min((np.dot(unit(d), u) for u in incident), key=lambda c: -c, default=-1.0) for d in DIRECTIONS]
    ranked = sorted(range(len(DIRECTIONS)), key=lambda k: clearance[k])
    interchange = len(station_lines[name]) > 1
    neighbours_xy = [xy for other, xy in station_xy.iterrows() if other != name and len(station_lines[other]) > 1]
    # each side one-line, then (interchanges only) two-line, before moving to the next side; the best side is the fallback
    candidates = [
        (k, wrap)
        for k in ranked
        for wrap in ((True,) if name in TWO_LINE else (False, True) if interchange else (False,))
    ] + [(ranked[0], False)]
    for attempt, (k, wrap) in enumerate(candidates):
        dx, dy = DIRECTIONS[k]
        label = ax.text(
            *(point + unit((dx, dy)) * (reach[name] + 2 * pt)),
            name.replace(" ", "\n", 1) if wrap else name,
            ha={1: "left", 0: "center", -1: "right"}[dx],
            va={1: "bottom", 0: "center", -1: "top"}[dy],
            fontsize=LABEL_SIZE,
            fontweight="semibold" if interchange else "normal",
            color=INK,
            zorder=6,
        )
        x0, y0, x1, y1 = label.get_window_extent(renderer).transformed(to_data).extents
        pad_box = margin * 2 if name in TWO_LINE else margin
        box = (x0 - pad_box, y0 - pad_box, x1 + pad_box, y1 + pad_box)
        if attempt == len(candidates) - 1 or not blocked(box, obstacles, boxes, np.array(neighbours_xy)):
            break
        label.remove()
    boxes.append(box)

    # Ordinary station: a tick in its line's colour on the label side, a bar across a terminus
    if not interchange:
        tangent = (
            unit(incident[-1] - incident[0])
            if len(incident) > 1
            else (unit(incident[0]) if incident else np.array([1.0, 0.0]))
        )
        normal = np.array([-tangent[1], tangent[0]])
        side = np.sign(np.dot(normal, unit(DIRECTIONS[k]))) or 1.0
        tip = point + normal * side * reach[name]
        tail = 2 * point - tip if len(incident) < 2 else point
        ax.plot(
            [tail[0], tip[0]],
            [tail[1], tip[1]],
            color=colors[station_lines[name][0]],
            linewidth=LINE_WIDTH * 0.75,
            solid_capstyle="butt",
            zorder=3,
        )

# Style
title = "Net-Zero Roadmap · network-metro-schematic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK, pad=6)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
