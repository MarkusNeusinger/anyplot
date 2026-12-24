""" anyplot.ai
network-metro-schematic: Schematic Metro Map with Lines and Interchanges
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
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
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per line in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: sizes in map units, on a map rescaled so that its wider side spans MAP_SPAN units
MAP_SPAN = 19.0
TRACK_GAP = 0.26  # spacing of parallel strokes on shared track, in grid units
TICK_LENGTH = 0.34  # how far a station tick reaches out from its line
SYMBOL_RADIUS = 0.3  # half width of an interchange symbol
LABEL_SIZE = 5.4  # geom_text size, about 11 px
CHAR_WIDTH = 0.2  # rough width of one label character in grid units
LABEL_HEIGHT = 0.38  # rough height of one label line in grid units


def rect_distance(points, x0, y0, x1, y1):
    """Smallest distance from any of the points to an axis-aligned rectangle."""
    dx = np.maximum(np.maximum(x0 - points[:, 0], 0), points[:, 0] - x1)
    dy = np.maximum(np.maximum(y0 - points[:, 1], 0), points[:, 1] - y1)
    return float(np.min(np.hypot(dx, dy))) if len(points) else np.inf


# Columns: set these to your table's column names
LINE = "Trail"  # role: line
STOP_ORDER = "Stop"  # role: stop_order
STATION = "Station"  # role: station
X = "Grid x"  # role: x
Y = "Grid y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("network.csv")
trails = {
    "Orchard Trail": [
        ("Appleby Gate", -1, 6),
        ("Cider Mill", 1, 6),
        ("Pear Hollow", 3, 6),
        ("Granary Cross", 6, 6),
        ("Market Square", 8, 6),
        ("Cheese Hall", 10, 6),
        ("Honey Lane", 12, 6),
        ("Plum Ridge", 14, 4),
        ("Quince Farm", 16, 2),
        ("Orchard Point", 18, 2),
    ],
    "Dairy Trail": [
        ("Highfold Dairy", 8, 12),
        ("Butter Cross", 8, 10),
        ("Mill Green", 8, 8),
        ("Market Square", 8, 6),
        ("Cheese Hall", 10, 6),
        ("Honey Lane", 12, 6),
        ("Clover Meadow", 14, 8),
        ("Goat Fell", 16, 8),
        ("Whey Farm", 18, 8),
    ],
    "Market Garden Trail": [
        ("Greenhouse Hill", 1, 10),
        ("Leek Field", 3, 10),
        (None, 4, 10),
        ("Herb Corner", 6, 8),
        ("Market Square", 8, 6),
        ("Bean Acre", 8, 4),
        ("Root Cellar", 8, 2),
        ("Potato Gate", 10, 0),
    ],
    "Grain Trail": [
        ("Wheatfield", 6, 2),
        ("Barley Bank", 6, 4),
        ("Granary Cross", 6, 6),
        ("Mill Green", 8, 8),
        ("Oat Brae", 10, 10),
        ("Bakehouse", 12, 10),
        ("Rye End", 14, 10),
    ],
}
df = pd.DataFrame(
    [
        {LINE: trail, STOP_ORDER: order, STATION: name, X: x, Y: y}
        for trail, stops in trails.items()
        for order, (name, x, y) in enumerate(stops, start=1)
    ]
)

# Plot: reads only df and the constants above
net = df.dropna(subset=[X, Y]).sort_values([LINE, STOP_ORDER], kind="stable")
map_scale = MAP_SPAN / max(np.ptp(net[X].astype(float)), np.ptp(net[Y].astype(float)) * 1.6, 1e-9)
net[X] = net[X].astype(float) * map_scale
net[Y] = net[Y].astype(float) * map_scale
lines = list(pd.unique(df[LINE].dropna()))
colors = {line: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, line in enumerate(lines)}  # repeats past 8 lines
paths = {line: net.loc[net[LINE] == line, [X, Y]].to_numpy(float) for line in lines}
paths = {line: pts for line, pts in paths.items() if len(pts) > 1}
lines = list(paths)
centroids = {line: pts.mean(axis=0) for line, pts in paths.items()}

# Shared track: every line on a segment gets its own slot, ordered by the side its line comes from
segment_lines = {}
for line, pts in paths.items():
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        segment_lines.setdefault(tuple(sorted([tuple(a), tuple(b)])), []).append(line)
offsets = {}
for (a, b), members in segment_lines.items():
    unit = (np.array(b) - np.array(a)) / np.hypot(*(np.array(b) - np.array(a)))
    normal = np.array([-unit[1], unit[0]])
    members = sorted(dict.fromkeys(members), key=lambda m: float((centroids[m] - np.array(a)) @ normal))
    for slot, member in enumerate(members):
        offsets[(a, b, member)] = normal * (slot - (len(members) - 1) / 2) * TRACK_GAP

# Offset strokes: miter joins at bends, a 45-degree jog where a straight run changes slot
strokes, stop_points = [], []
for line, pts in paths.items():
    seg_offsets, seg_units, sizes = [], [], []
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        key = tuple(sorted([tuple(a), tuple(b)]))
        seg_offsets.append(offsets[(*key, line)])
        seg_units.append((b - a) / np.hypot(*(b - a)))
        sizes.append(len(set(segment_lines[key])))
    rows = net[net[LINE] == line]
    for i, vertex in enumerate(pts):
        k1, k2 = max(i - 1, 0), min(i, len(seg_offsets) - 1)
        (off1, u1), (off2, u2) = (seg_offsets[k1], seg_units[k1]), (seg_offsets[k2], seg_units[k2])
        if abs(u1[0] * u2[1] - u1[1] * u2[0]) < 1e-9:
            # the jog runs on the side with fewer lines, so the station keeps its shared-track slot
            jog = np.hypot(*(off2 - off1))
            if jog < 1e-9:
                placed, station_at = [vertex + off1], vertex + off1
            elif sizes[k1] < sizes[k2]:
                placed, station_at = [vertex + off1 - u1 * jog, vertex + off2], vertex + off2
            else:
                placed, station_at = [vertex + off1, vertex + off2 + u2 * jog], vertex + off1
        else:
            n1, n2 = np.array([-u1[1], u1[0]]), np.array([-u2[1], u2[0]])
            station_at = vertex + np.linalg.solve(np.array([n1, n2]), np.array([off1 @ n1, off2 @ n2]))
            placed = [station_at]
        strokes += [{LINE: line, "px": p[0], "py": p[1]} for p in placed]
        name = rows[STATION].iloc[i]
        if isinstance(name, str) and name.strip():
            stop_points.append({"name": name.strip(), "line": line, "points": [station_at], "normal": [-u2[1], u2[0]]})
stroke_df = pd.DataFrame(strokes)
stroke_df[LINE] = pd.Categorical(stroke_df[LINE], categories=lines)

# Stations: an interchange is a station name served by more than one line
stations = {}
for stop in stop_points:
    stations.setdefault(stop["name"], []).append(stop)
interchanges = {name: stops for name, stops in stations.items() if len({s["line"] for s in stops}) > 1}

# Interchange symbols: one rounded capsule spanning every stroke that meets there
angles = np.linspace(0, 2 * np.pi, 49)
symbol_rows, symbol_outlines = [], {}
for k, (symbol_name, stops) in enumerate(interchanges.items()):
    pts = np.array([p for s in stops for p in s["points"]])
    gaps = np.linalg.norm(pts[:, None] - pts[None], axis=2)
    i, j = np.unravel_index(np.argmax(gaps), gaps.shape)
    start, end = pts[i], pts[j]
    axis_angle = np.arctan2(*(end - start)[::-1]) if gaps[i, j] > 1e-9 else 0.0
    half = angles[angles <= np.pi]
    arc_end = end + SYMBOL_RADIUS * np.c_[np.cos(axis_angle - np.pi / 2 + half), np.sin(axis_angle - np.pi / 2 + half)]
    arc_start = (
        start + SYMBOL_RADIUS * np.c_[np.cos(axis_angle + np.pi / 2 + half), np.sin(axis_angle + np.pi / 2 + half)]
    )
    outline = np.vstack([arc_end, arc_start])
    symbol_outlines[symbol_name] = outline
    symbol_rows += [{"group": k, "sx": p[0], "sy": p[1]} for p in outline]
symbol_df = pd.DataFrame(symbol_rows, columns=["group", "sx", "sy"])

# Station names: each goes to the free spot around its station farthest from strokes, capsules and names
stroke_cloud = []
for line in lines:
    pts = stroke_df.loc[stroke_df[LINE] == line, ["px", "py"]].to_numpy(float)
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        steps = max(int(np.hypot(*(b - a)) / 0.08), 1)
        stroke_cloud.append(a + (b - a) * np.linspace(0, 1, steps + 1)[:, None])
stroke_cloud = np.vstack(stroke_cloud)
station_centers = {name: np.mean([p for s in stops for p in s["points"]], axis=0) for name, stops in stations.items()}
directions = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
candidates = {}
for name, stops in stations.items():
    center = station_centers[name]
    width, reach = len(name) * CHAR_WIDTH, SYMBOL_RADIUS + 0.18 if name in interchanges else TICK_LENGTH + 0.12
    if name in interchanges:
        span = np.array([p for s in stops for p in s["points"]])
        reach += float(np.max(np.linalg.norm(span - center, axis=1)))
    others = np.array([c for n, c in station_centers.items() if n != name])
    other_symbols = [o for n, o in symbol_outlines.items() if n != name]
    other_symbols = np.vstack(other_symbols) if other_symbols else np.empty((0, 2))
    candidates[name] = []
    # an interchange name may also break onto two lines, at a small cost, when one line does not fit beside its symbol
    variants = [(name, width, 1, 0.0)]
    if name in interchanges and " " in name:
        words = name.split(" ", 1)
        variants.append(("\n".join(words), max(len(w) for w in words) * CHAR_WIDTH, 2, 0.5))
    for (text, text_width, text_lines, wrap_cost), ((dx, dy), extra) in [
        (v, (d, e)) for v in variants for e in (0.0, 0.45) for d in directions
    ]:
        anchor = center + np.array([dx, dy]) / np.hypot(dx, dy) * (reach + extra)
        text_height = LABEL_HEIGHT * text_lines
        x0 = anchor[0] - (text_width if dx < 0 else 0 if dx > 0 else text_width / 2)
        y0 = anchor[1] - (text_height if dy < 0 else 0 if dy > 0 else text_height / 2)
        box = (x0, y0, x0 + text_width, y0 + text_height)
        fixed = min(
            rect_distance(stroke_cloud, *box), rect_distance(others, *box) - 0.1, rect_distance(other_symbols, *box)
        )
        # a name must sit nearer its own station than any other station, or it reads as that station's second name
        own_gap = rect_distance(center[None], *box)
        bonus = (0.05 if dy == 0 else 0) - extra - wrap_cost - (4 if rect_distance(others, *box) < own_gap - 0.1 else 0)
        candidates[name].append((fixed, bonus, anchor, dx, dy, box, text))


def label_score(option, boxes):
    """Clearance of a name's spot, capped, minus heavy costs for touching a stroke and for overlapping names."""
    fixed, bonus, _, _, _, box, _ = option
    gaps = [np.hypot(max(b[0] - box[2], box[0] - b[2], 0), max(b[1] - box[3], box[1] - b[3], 0)) for b in boxes]
    overlap = sum(
        max(min(b[2], box[2]) - max(b[0], box[0]), 0) * max(min(b[3], box[3]) - max(b[1], box[1]), 0) for b in boxes
    )
    return min(fixed, 0.6, *gaps) + bonus - (10 if fixed < 0.05 else 0) - 20 * overlap


# Each pass re-places every name against where all the other names sit now
chosen = {name: max(options, key=lambda c: label_score(c, [])) for name, options in candidates.items()}
for _ in range(6):
    for name, options in candidates.items():
        boxes = [c[5] for n, c in chosen.items() if n != name]
        chosen[name] = max(options, key=lambda c: label_score(c, boxes))

placed_boxes, label_rows, tick_rows = [], [], []
for name, (_, _, anchor, dx, dy, box, text) in chosen.items():
    stops = stations[name]
    placed_boxes.append(box)
    label_rows.append(
        {
            "lx": anchor[0],
            "ly": anchor[1],
            "label": text,
            "hjust": 1.0 if dx < 0 else 0.0 if dx > 0 else 0.5,
            "vjust": 1.0 if dy < 0 else 0.0 if dy > 0 else 0.5,
        }
    )
    if name not in interchanges:
        stop = stops[0]
        normal = np.array(stop["normal"], dtype=float)
        side = 1.0 if np.dot(normal, [dx, dy]) >= 0 else -1.0
        base = np.mean(stop["points"], axis=0)
        tip = base + normal * side * TICK_LENGTH
        tick_rows.append({LINE: stop["line"], "tx": base[0], "ty": base[1], "tx2": tip[0], "ty2": tip[1]})
label_df = pd.DataFrame(label_rows)
tick_df = pd.DataFrame(tick_rows)
tick_df[LINE] = pd.Categorical(tick_df[LINE], categories=lines)

# Map extent with room for the names
xs = np.r_[stroke_df["px"], [b[0] for b in placed_boxes], [b[2] for b in placed_boxes]]
ys = np.r_[stroke_df["py"], [b[1] for b in placed_boxes], [b[3] for b in placed_boxes]]
pad = 0.3
xlim, ylim = [xs.min() - pad, xs.max() + pad], [ys.min() - pad, ys.max() + pad]

title = "Valley Farm Trails · network-metro-schematic · python · letsplot · anyplot.ai"
title_size = max(round(16 * 67 / len(title)), 11) if len(title) > 67 else 16

plot = (
    ggplot()
    + geom_path(aes(x="px", y="py", color=LINE, group=LINE), data=stroke_df, size=3.6)
    + geom_segment(aes(x="tx", y="ty", xend="tx2", yend="ty2", color=LINE), data=tick_df, size=3.0, show_legend=False)
    + geom_polygon(aes(x="sx", y="sy", group="group"), data=symbol_df, fill=PAGE_BG, color=INK, size=1.4)
    + geom_text(
        aes(x="lx", y="ly", label="label", hjust="hjust", vjust="vjust"), data=label_df, size=LABEL_SIZE, color=INK
    )
    + scale_color_manual(values=[colors[line] for line in lines], limits=lines, name=LINE)
    + scale_x_continuous(expand=[0, 0])
    + scale_y_continuous(expand=[0, 0])
    + coord_fixed(ratio=1, xlim=xlim, ylim=ylim)
    + labs(title=title)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_text=element_text(color=INK_SOFT, size=11),
        legend_title=element_text(color=INK, size=12),
        legend_position="bottom",
    )
)
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
