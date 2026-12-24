""" anyplot.ai
network-metro-schematic: Schematic Metro Map with Lines and Interchanges
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from matplotlib.textpath import TextPath
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_polygon,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per line in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: label directions in order of preference (N, S, E, W, then the diagonals)
LABEL_DIRECTIONS = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)]
LABEL_PT = 8.5  # station name size in points
# Names pinned to one side of their station; stacked names wrap onto one line per word
FIXED_DIRECTION = {"Schema Freeze": (-1, 1), "Contract Tests": (0, -1), "API v3 Beta": (0, -1)}
STACKED = {"Schema Freeze", "Contract Tests", "API v3 Beta"}

# Columns: set these to your table's column names
LINE = "Workstream"  # role: line
STOP_ORDER = "Stop order"  # role: stop_order
STATION = "Milestone"  # role: station
X = "Grid x"  # role: x
Y = "Grid y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("roadmap.csv")
# A software platform roadmap drawn as a metro map: each workstream is a line,
# each milestone a station, and milestones shared by several teams are interchanges.
routes = {
    "Core API": [
        ("API Spec RFC", 0, 4),
        ("Auth Service", 2, 4),
        ("Rate Limiter", 4, 4),
        ("Schema Freeze", 6, 4),
        ("Contract Tests", 8, 4),
        ("API v3 Beta", 10, 4),
        ("Load Testing", 12, 4),
        ("GA Release", 15, 4),
        ("v2 Sunset", 17, 4),
    ],
    "Web Client": [
        ("Design Tokens", 2, 8),
        ("Component Kit", 4, 8),
        ("Dark Mode", 5, 7),
        (None, 6, 6),
        ("Schema Freeze", 6, 4),
        ("Contract Tests", 8, 4),
        ("API v3 Beta", 10, 4),
        ("Beta UI", 12, 6),
        ("Usability Study", 15, 6),
        ("Web Launch", 17, 6),
    ],
    "Data Platform": [
        ("Event Schema", 1, 0),
        ("Ingest Workers", 3, 0),
        (None, 6, 0),
        ("Stream Jobs", 6, 2),
        ("Schema Freeze", 6, 4),
        ("Feature Store", 8, 6),
        ("Inference API", 8, 8),
    ],
    "Mobile App": [
        ("Mobile SDK", 12, 8),
        ("Beta UI", 12, 6),
        ("Load Testing", 12, 4),
        ("Push Alerts", 12, 2),
        ("Store Release", 12, 0),
    ],
    "Infrastructure": [
        ("Cluster Upgrade", 15, 0),
        ("Observability", 15, 2),
        ("GA Release", 15, 4),
        ("Usability Study", 15, 6),
        ("Multi-Region", 15, 8),
    ],
}
df = pd.DataFrame(
    [
        {LINE: line, STOP_ORDER: order, STATION: station, X: x, Y: y}
        for line, stops in routes.items()
        for order, (station, x, y) in enumerate(stops, start=1)
    ]
)

# Plot: reads only df and the constants above
lines = df[LINE].dropna().unique().tolist()
rows = df.dropna(subset=[LINE, X, Y]).copy()
rows[STATION] = rows[STATION].fillna("").astype(str).str.strip()
rows = rows.sort_values([LINE, STOP_ORDER], kind="stable")
paths = {line: rows[rows[LINE] == line] for line in lines}
paths = {line: grp for line, grp in paths.items() if len(grp) > 0}

# Grid step: the smallest non-zero x or y step along any line sets every size in data units
steps = np.concatenate([np.abs(np.diff(grp[[X, Y]].to_numpy(float), axis=0)).ravel() for grp in paths.values()])
step = steps[steps > 1e-9].min() if (steps > 1e-9).any() else 1.0
span_x = rows[X].max() - rows[X].min() + 4.5 * step
span_y = rows[Y].max() - rows[Y].min() + 2.5 * step
unit_pt = min(7.6 * 72 / span_x, 3.4 * 72 / span_y)  # points per data unit on the fixed-ratio panel

stroke = 0.17 * step  # line width in data units
lane_gap = 1.2 * stroke  # distance between parallel strokes on shared track
ring = 1.15 * stroke  # interchange symbol radius around the outermost lane

# Which lines run on each track segment, and the direction the first of them travels it
segment_lines, segment_dir = {}, {}
for line, grp in paths.items():
    pts = grp[[X, Y]].to_numpy(float)
    for p, q in zip(pts[:-1], pts[1:], strict=False):
        if np.allclose(p, q):
            continue
        key = tuple(sorted([tuple(p), tuple(q)]))
        segment_dir.setdefault(key, q - p)
        if line not in segment_lines.setdefault(key, []):
            segment_lines[key].append(line)

# Offset every line sideways on shared track and join the offset segments at each vertex
path_rows, vertex_points, incident = [], {}, {}
for line, grp in paths.items():
    pts = grp[[X, Y]].to_numpy(float)
    names = grp[STATION].tolist()
    keep = [0] + [k for k in range(1, len(pts)) if not np.allclose(pts[k], pts[k - 1])]
    pts, names = pts[keep], [names[k] for k in keep]
    offsets = []
    for p, q in zip(pts[:-1], pts[1:], strict=False):
        key = tuple(sorted([tuple(p), tuple(q)]))
        d = segment_dir[key] / np.hypot(*segment_dir[key])
        users = segment_lines[key]
        offsets.append((users.index(line) - (len(users) - 1) / 2) * lane_gap * np.array([-d[1], d[0]]))
    for k, p in enumerate(pts):
        if len(pts) == 1:
            joined = [p]
        elif k == 0 or k == len(pts) - 1:
            joined = [p + offsets[min(k, len(offsets) - 1)]]
        else:
            d_in, d_out = pts[k] - pts[k - 1], pts[k + 1] - pts[k]
            det = d_in[0] * -d_out[1] + d_out[0] * d_in[1]
            if abs(det) < 1e-9:
                joined = (
                    [p + offsets[k - 1]]
                    if np.allclose(offsets[k - 1], offsets[k])
                    else [p + offsets[k - 1], p + offsets[k]]
                )
            else:
                rhs = offsets[k] - offsets[k - 1]
                t = (rhs[0] * -d_out[1] + d_out[0] * rhs[1]) / det
                joined = [p + offsets[k - 1] + t * d_in]
        for v in joined:
            path_rows.append({LINE: line, "px": v[0], "py": v[1]})
        if names[k]:
            vertex_points.setdefault(names[k], []).extend(joined)
            for j in (k - 1, k + 1):
                if 0 <= j < len(pts):
                    incident.setdefault(names[k], []).append(np.degrees(np.arctan2(*(pts[j] - p)[::-1])))
track = pd.DataFrame(path_rows)

# Stations: an interchange serves more than one line, every other station is a dot in its line's colour
named = rows[rows[STATION] != ""]
stations = named.groupby(STATION, sort=False).agg(sx=(X, "first"), sy=(Y, "first"), line=(LINE, "first"))
stations["n_lines"] = named.groupby(STATION, sort=False)[LINE].nunique()
stations = stations[stations.index.isin(vertex_points.keys())]

# Interchange symbol: a capsule around the outermost lane positions of the station
capsules, reach = [], {}
for name in stations[stations["n_lines"] > 1].index:
    pts = np.array(vertex_points[name])
    dist = np.hypot(*(pts[:, None, :] - pts[None, :, :]).transpose(2, 0, 1))
    i, j = np.unravel_index(np.argmax(dist), dist.shape)
    a, b = pts[i], pts[j]
    axis_dir = (b - a) / dist[i, j] if dist[i, j] > 1e-9 else np.array([1.0, 0.0])
    base = np.arctan2(axis_dir[1], axis_dir[0])
    arc = np.linspace(-np.pi / 2, np.pi / 2, 24)
    outline = np.vstack(
        [
            b + ring * np.column_stack([np.cos(base + arc), np.sin(base + arc)]),
            a + ring * np.column_stack([np.cos(base + np.pi + arc), np.sin(base + np.pi + arc)]),
        ]
    )
    capsules.append(pd.DataFrame({"cx": outline[:, 0], "cy": outline[:, 1], "station": name}))
    reach[name] = dist[i, j] / 2 + ring
capsule_df = pd.concat(capsules, ignore_index=True) if capsules else pd.DataFrame(columns=["cx", "cy", "station"])
dots = stations[stations["n_lines"] == 1].rename(columns={"line": LINE})

# Station names: greedily pick the side that crosses no track, station or earlier name
samples = []
for _, grp in track.groupby(LINE, sort=False):
    v = grp[["px", "py"]].to_numpy()
    for p, q in zip(v[:-1], v[1:], strict=False):
        n = max(2, int(np.hypot(*(q - p)) / (0.05 * step)))
        samples.append(p + np.linspace(0, 1, n)[:, None] * (q - p))
samples.append(stations[["sx", "sy"]].to_numpy())
samples = np.vstack(samples)
placed, label_rows = [], []
keep_out = [(name, st["sx"], st["sy"], reach.get(name, stroke) + 0.3 * step) for name, st in stations.iterrows()]
crowding = stations["n_lines"] * 10 + [len(incident.get(name, [])) for name in stations.index]
for name, st in stations.loc[crowding.sort_values(ascending=False, kind="stable").index].iterrows():
    r = reach.get(name, 1.1 * stroke) + 0.18 * step
    is_hub = st["n_lines"] > 1
    parts = name.split(" ", 1) if name in STACKED else [name]
    w = max(TextPath((0, 0), part, size=LABEL_PT).get_extents().width for part in parts) / unit_pt
    text_h = 1.1 * LABEL_PT * len(parts) / unit_pt
    best = None
    for rank, (dx, dy) in enumerate([FIXED_DIRECTION[name]] if name in FIXED_DIRECTION else LABEL_DIRECTIONS):
        ax_, ay_ = st["sx"] + r * dx / np.hypot(dx, dy), st["sy"] + r * dy / np.hypot(dx, dy)
        x0 = ax_ - w * {1: 0.0, -1: 1.0, 0: 0.5}[dx]
        y0 = ay_ - text_h * {1: 0.0, -1: 1.0, 0: 0.5}[dy]
        box = (x0, y0, x0 + w, y0 + text_h)
        pad, gap_x, gap_y = 0.6 * stroke, 0.2 * step, 0.05 * step
        inside = (
            (samples[:, 0] > box[0] - pad)
            & (samples[:, 0] < box[2] + pad)
            & (samples[:, 1] > box[1] - pad)
            & (samples[:, 1] < box[3] + pad)
        ).sum()
        clash = sum(
            box[0] < o[2] + gap_x and o[0] < box[2] + gap_x and box[1] < o[3] + gap_y and o[1] < box[3] + gap_y
            for o in placed
        )
        # A name that comes close to another station reads as that station's name
        near = sum(
            abs(box[0] + box[2] - 2 * ox) / 2 < w / 2 + keep and abs(box[1] + box[3] - 2 * oy) / 2 < text_h / 2 + keep
            for other, ox, oy, keep in keep_out
            if other != name
        )
        angle = np.degrees(np.arctan2(dy, dx))
        gap = min((abs((angle - a + 180) % 360 - 180) for a in incident.get(name, [])), default=180)
        score = (inside + 20 * clash + 10 * near, gap < 45, rank)
        if best is None or score < best[0]:
            best = (score, box, ax_, ay_, dx, dy)
    _, box, ax_, ay_, dx, dy = best
    placed.append(box)
    label_rows.append(
        {
            "lx": ax_,
            "ly": ay_,
            "label": "\n".join(parts),
            "ha": {1: "left", -1: "right", 0: "center"}[dx],
            "va": {1: "bottom", -1: "top", 0: "center"}[dy],
            "kind": "interchange" if is_hub else "stop",
        }
    )
labels = pd.DataFrame(label_rows)

boxes = np.array(placed)
margin = 0.25 * step
xlim = (min(track["px"].min(), boxes[:, 0].min()) - margin, max(track["px"].max(), boxes[:, 2].max()) + margin)
ylim = (min(track["py"].min(), boxes[:, 1].min()) - margin, max(track["py"].max(), boxes[:, 3].max()) + margin)

line_size = stroke * unit_pt / np.sqrt(np.pi)
title = "Platform 3.0 Roadmap · network-metro-schematic · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot()
    + geom_path(track, aes(x="px", y="py", color=LINE, group=LINE), size=line_size, lineend="round", linejoin="round")
    + geom_point(
        dots,
        aes(x="sx", y="sy", fill=LINE),
        shape="o",
        color=PAGE_BG,
        size=line_size * 1.6,
        stroke=0.6,
        show_legend=False,
    )
    + geom_polygon(capsule_df, aes(x="cx", y="cy", group="station"), fill=PAGE_BG, color=INK, size=0.75)
    # Interchanges are where workstreams meet, so their names carry the strongest ink
    + geom_text(
        labels[labels["kind"] == "stop"],
        aes(x="lx", y="ly", label="label", ha="ha", va="va"),
        size=LABEL_PT,
        color=INK_SOFT,
    )
    + geom_text(
        labels[labels["kind"] == "interchange"],
        aes(x="lx", y="ly", label="label", ha="ha", va="va"),
        size=LABEL_PT,
        color=INK,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=lines, name=LINE)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=lines, guide=None)
    + guides(color=guide_legend(override_aes={"size": line_size}))
    + coord_fixed(ratio=1, xlim=xlim, ylim=ylim, expand=False)
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=title_size, weight="bold", ha="center", margin={"b": 8}),
        legend_position="bottom",
        legend_direction="horizontal",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(color=INK, size=9, weight="bold"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_key_width=26,
        plot_margin=0.03,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
