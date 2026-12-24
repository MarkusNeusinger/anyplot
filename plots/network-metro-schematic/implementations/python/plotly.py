""" anyplot.ai
network-metro-schematic: Schematic Metro Map with Lines and Interchanges
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per metro line in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LINE_WIDTH = 7  # stroke width of a metro line, layout px
STATION_FONT = 11  # station name size, layout px
WIDTH, HEIGHT = 800, 450
MARGIN = {"l": 20, "r": 20, "t": 56, "b": 56}


def miter_path(points, offsets):
    """Shift a polyline by a per-segment offset vector, joining the shifted segments at their crossings."""
    path = [points[0] + offsets[0]]
    for i in range(1, len(points) - 1):
        u1 = points[i] - points[i - 1]
        u2 = points[i + 1] - points[i]
        if abs(u1[0] * u2[1] - u1[1] * u2[0]) < 1e-9:
            path.append(points[i] + offsets[i - 1])
            if np.linalg.norm(offsets[i] - offsets[i - 1]) > 1e-9:
                path.append(points[i] + offsets[i])
        else:
            t = np.linalg.solve(np.column_stack([u1, -u2]), offsets[i] - offsets[i - 1])[0]
            path.append(points[i] + offsets[i - 1] + t * u1)
    path.append(points[-1] + offsets[-1])
    return np.array(path)


# Columns: set these to your table's column names
LINE = "Line"  # role: line
STOP_ORDER = "Stop order"  # role: stop_order
STATION = "Station"  # role: station
X = "Grid x"  # role: x
Y = "Grid y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("metro.csv")
routes = {
    "Opera Line": [
        ("Conservatory", 0, 5),
        ("Ballet School", 2, 5),
        ("Concert Hall", 4, 5),
        ("Choir Lane", 6, 5),
        ("Arts Plaza", 8, 5),
        ("Museum Quarter", 10, 5),
        ("Print Works", 12, 5),
        ("Organ Works", 14, 7),
        ("Opera House", 16, 7),
    ],
    "Gallery Line": [
        ("Sculpture Park", 2, 1),
        ("", 4, 1),
        ("Studio Row", 6, 3),
        ("Arts Plaza", 8, 5),
        ("Museum Quarter", 10, 5),
        ("Print Works", 12, 5),
        ("Photo Gallery", 14, 3),
        ("Modern Art Museum", 16, 1),
    ],
    "Cinema Line": [
        ("Film Archive", 8, 9),
        ("Screen Studios", 8, 7),
        ("Arts Plaza", 8, 5),
        ("Animation Lab", 8, 3),
        ("Soundstage", 8, 1),
    ],
    "Jazz Line": [
        ("Record Hall", 0, 9),
        ("Swing Street", 2, 7),
        ("Concert Hall", 4, 5),
        ("Studio Row", 6, 3),
        ("Soundstage", 8, 1),
        ("Drum Factory", 10, 1),
        ("Bandstand Pier", 12, 1),
    ],
    "Radio Line": [
        ("Broadcast House", 6, 9),
        ("Screen Studios", 8, 7),
        ("Podcast Lofts", 10, 7),
        ("Vinyl Market", 12, 9),
        ("Antenna Hill", 14, 9),
    ],
}
df = pd.DataFrame(
    [
        {LINE: line, STOP_ORDER: order, STATION: name, X: x, Y: y}
        for line, stops in routes.items()
        for order, (name, x, y) in enumerate(stops, start=1)
    ]
)

# Plot: reads only df and the constants above
rows = df.dropna(subset=[LINE, X, Y]).sort_values(STOP_ORDER, kind="stable")
rows[STATION] = rows[STATION].fillna("").astype(str).str.strip()
lines = list(dict.fromkeys(rows[LINE]))
colors = {line: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, line in enumerate(lines)}  # cycles like a colorway
route_points = {line: rows.loc[rows[LINE] == line, [X, Y]].to_numpy(dtype=float) for line in lines}
route_points = {
    line: pts[np.r_[True, np.any(np.diff(pts, axis=0) != 0, axis=1)]]
    for line, pts in route_points.items()
    if len(pts) > 1
}
route_points = {line: pts for line, pts in route_points.items() if len(pts) > 1}

# Equal x and y scales: one pixel-per-unit factor fitted to the plot area
x_min, x_max = rows[X].min(), rows[X].max()
y_min, y_max = rows[Y].min(), rows[Y].max()
span = max(x_max - x_min, y_max - y_min, 1e-9)
pad_x, pad_y = 0.16 * span, 0.07 * span
plot_w = WIDTH - MARGIN["l"] - MARGIN["r"]
plot_h = HEIGHT - MARGIN["t"] - MARGIN["b"]
px_per_unit = min(plot_w / (x_max - x_min + 2 * pad_x), plot_h / (y_max - y_min + 2 * pad_y))
x_mid, y_mid = (x_min + x_max) / 2, (y_min + y_max) / 2
x_range = [x_mid - plot_w / px_per_unit / 2, x_mid + plot_w / px_per_unit / 2]
y_range = [y_mid - plot_h / px_per_unit / 2, y_mid + plot_h / px_per_unit / 2]
gap = (LINE_WIDTH + 1.5) / px_per_unit  # centre-to-centre distance of parallel strokes

# Shared track: every line on a segment, in line order, with the first line's travel direction
segment_lines, segment_dir = {}, {}
for line, pts in route_points.items():
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        key = frozenset((tuple(a), tuple(b)))
        if line not in segment_lines.setdefault(key, []):
            segment_lines[key].append(line)
        segment_dir.setdefault(key, (b - a) / np.linalg.norm(b - a))

drawn_paths = {}
for line, pts in route_points.items():
    offsets = []
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        key = frozenset((tuple(a), tuple(b)))
        sharing = segment_lines[key]
        normal = np.array([-segment_dir[key][1], segment_dir[key][0]])
        offsets.append((sharing.index(line) - (len(sharing) - 1) / 2) * gap * normal)
    drawn_paths[line] = miter_path(pts, offsets)

# Stations: an interchange serves more than one line; its symbol spans every stroke beside it
stations = rows[rows[STATION] != ""].groupby(STATION, sort=False)
station_table = pd.DataFrame(
    {X: stations[X].first(), Y: stations[Y].first(), "lines": stations[LINE].agg(lambda s: list(dict.fromkeys(s)))}
)
station_table["interchange"] = station_table["lines"].str.len() > 1
station_table["bundle"] = [
    max((len(v) for k, v in segment_lines.items() if (x, y) in k), default=1)
    for x, y in zip(station_table[X], station_table[Y], strict=False)
]
station_table["size"] = np.where(
    station_table["interchange"],
    LINE_WIDTH * 2.1 + (station_table["bundle"] - 1) * gap * px_per_unit,
    LINE_WIDTH * 1.75,
)

fig = go.Figure()
for line in lines:
    if line not in drawn_paths:
        continue
    path = drawn_paths[line]
    fig.add_trace(
        go.Scatter(
            x=path[:, 0],
            y=path[:, 1],
            mode="lines",
            name=line,
            line={"color": colors[line], "width": LINE_WIDTH},
            hoverinfo="name",
        )
    )

# Ordinary stations: a dot in the line's colour, wider than the stroke
for line in lines:
    local = station_table[~station_table["interchange"] & station_table["lines"].map(lambda ls, ln=line: ln in ls)]
    fig.add_trace(
        go.Scatter(
            x=local[X],
            y=local[Y],
            mode="markers",
            marker={
                "size": local["size"],
                "color": colors[line],
                "opacity": 1,
                "line": {"color": PAGE_BG, "width": 1.5},
            },
            text=local.index,
            hovertemplate="%{text}<br>" + line + "<extra></extra>",
            showlegend=False,
        )
    )

# Interchanges: page-coloured fill, ink outline
hubs = station_table[station_table["interchange"]]
fig.add_trace(
    go.Scatter(
        x=hubs[X],
        y=hubs[Y],
        mode="markers",
        marker={"size": hubs["size"], "color": PAGE_BG, "opacity": 1, "line": {"color": INK, "width": 2.5}},
        text=[f"{name}<br>{' · '.join(ls)}" for name, ls in zip(hubs.index, hubs["lines"], strict=False)],
        hovertemplate="%{text}<extra>interchange</extra>",
        showlegend=False,
    )
)

# Station names: per station, the side whose label box stays clear of strokes, markers and placed names
samples = np.vstack(
    [
        np.vstack(
            [
                np.linspace(p, q, 2 + int(np.linalg.norm(q - p) * px_per_unit / 3))
                for p, q in zip(path[:-1], path[1:], strict=False)
            ]
        )
        for path in drawn_paths.values()
    ]
)
stroke_pad = LINE_WIDTH / 2 / px_per_unit
candidates = [
    ("middle right", 1, 0),
    ("middle left", -1, 0),
    ("top center", 0, 1),
    ("bottom center", 0, -1),
    ("bottom right", 1, -1),
    ("top left", -1, 1),
    ("top right", 1, 1),
    ("bottom left", -1, -1),
]
placed_boxes, positions, label_text = {}, {}, {}
label_order = list(station_table.sort_values("interchange", ascending=False, kind="stable").index)
for name in label_order * 2:  # second pass re-places each name with every other name known
    placed_boxes.pop(name, None)
    sx0, sy0, size = station_table.loc[name, [X, Y, "size"]]
    r = (size / 2 + 2) / px_per_unit
    # A multi-word name may also wrap onto two lines at its most central space, for a narrower box
    variants = [[name]]
    spaces = [i for i, ch in enumerate(name) if ch == " "]
    if spaces:
        cut = min(spaces, key=lambda i: abs(i - len(name) / 2))
        variants.append([name[:cut], name[cut + 1 :]])
    best = None
    options = [(parts, rank + 10 * (len(parts) > 1), c) for parts in variants for rank, c in enumerate(candidates)]
    for parts, rank, (pos, dx, dy) in options:
        w = max(map(len, parts)) * STATION_FONT * 0.52 / px_per_unit
        h = len(parts) * STATION_FONT * 1.25 / px_per_unit
        cx = sx0 + dx * (r + w / 2)
        cy = sy0 + dy * (r + h / 2)
        box = (cx - w / 2 - stroke_pad, cx + w / 2 + stroke_pad, cy - h / 2 - stroke_pad, cy + h / 2 + stroke_pad)
        inside = (
            (samples[:, 0] > box[0]) & (samples[:, 0] < box[1]) & (samples[:, 1] > box[2]) & (samples[:, 1] < box[3])
        )
        clash = sum(
            not (box[1] < b[0] or b[1] < box[0] or box[3] < b[2] or b[3] < box[2]) for b in placed_boxes.values()
        )
        markers = (
            (station_table[X] > box[0])
            & (station_table[X] < box[1])
            & (station_table[Y] > box[2])
            & (station_table[Y] < box[3])
        ).sum()
        outside = box[0] < x_range[0] or box[1] > x_range[1] or box[2] < y_range[0] or box[3] > y_range[1]
        # A name whose box centre sits nearer another station reads as that station's name
        own = np.hypot(cx - sx0, cy - sy0)
        nearer = (np.hypot(station_table[X] - cx, station_table[Y] - cy) < own).sum()
        score = inside.sum() * 100 + clash * 400 + markers * 400 + nearer * 600 + outside * 1000 + rank
        if best is None or score < best[0]:
            best = (score, pos, box, "<br>".join(parts))
    positions[name] = best[1]
    placed_boxes[name] = best[2]
    label_text[name] = best[3]

fig.add_trace(
    go.Scatter(
        x=station_table[X],
        y=station_table[Y],
        mode="markers+text",
        text=[label_text[name] for name in station_table.index],
        textposition=[positions[name] for name in station_table.index],
        textfont={"size": STATION_FONT, "color": INK},
        marker={"size": station_table["size"] + 4, "color": "rgba(0,0,0,0)", "line": {"width": 0}},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Style
title = "Arts District Metro · network-metro-schematic · python · plotly · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial, Helvetica, sans-serif"},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center", "y": 0.965},
    xaxis={"range": x_range, "visible": False, "fixedrange": False},
    yaxis={"range": y_range, "visible": False, "scaleanchor": "x", "scaleratio": 1},
    legend={
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "y": -0.02,
        "yanchor": "top",
        "font": {"size": 11, "color": INK_SOFT},
        "bgcolor": "rgba(0,0,0,0)",
        "itemwidth": 40,
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
