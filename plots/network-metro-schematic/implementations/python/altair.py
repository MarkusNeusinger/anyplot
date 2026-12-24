""" anyplot.ai
network-metro-schematic: Schematic Metro Map with Lines and Interchanges
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per line in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: drawing sizes in screen px of the 800 x 450 chart
STROKE_PX = 7.0  # width of a line stroke
GAP_PX = 1.5  # gap between parallel strokes on shared track
TICK_PX = 6.0  # how far a station tick reaches past the stroke edge
RING_PX = 2.0  # outline width of an interchange symbol
LABEL_PX = 10  # station name font size
VIEW_W, VIEW_H = 780, 410  # plotting area left inside the padding and below the title

# Columns: set these to your table's column names
LINE = "Line"  # role: line
STOP_ORDER = "Stop order"  # role: stop_order
STATION = "Station"  # role: station
X = "x"  # role: x
Y = "y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("metro.csv")
routes = {
    "Airport Express": [
        ("Airport", 0, 9),
        ("Expo Park", 2, 9),
        ("", 4, 9),
        ("Riverside Park", 6, 7),
        ("Central Station", 8, 5),
        ("Opera House", 10, 3),
        ("Cruise Terminal", 10, 1),
    ],
    "Coastal Line": [
        ("Sunset Beach", 0, 5),
        ("Aquarium", 2, 5),
        ("Art Gallery", 5, 5),
        ("Central Station", 8, 5),
        ("Grand Bazaar", 10, 5),
        ("Royal Palace", 12, 5),
        ("Sky Tower", 14, 5),
        ("Castle Hill", 16, 5),
    ],
    "Garden Line": [
        ("Botanic Garden", 8, 9),
        ("Science Museum", 8, 7),
        ("Central Station", 8, 5),
        ("Thermal Baths", 8, 3),
        ("Old Fort", 8, 1),
    ],
    "Harbour Line": [
        ("Ferry Pier", 1, 1),
        ("Old Town", 3, 3),
        ("Art Gallery", 5, 5),
        ("Central Station", 8, 5),
        ("Grand Bazaar", 10, 5),
        ("Royal Palace", 12, 5),
        ("Harbour Front", 14, 3),
        ("Marina", 16, 1),
    ],
    "Heritage Tram": [
        ("Old Fort", 8, 1),
        ("Cruise Terminal", 10, 1),
        ("Fish Market", 12, 1),
        ("Seafront", 14, 1),
        ("Marina", 16, 1),
        ("Lighthouse", 18, 1),
    ],
}
df = pd.DataFrame(
    [
        {LINE: line, STOP_ORDER: i + 1, STATION: name, X: x, Y: y}
        for line, stops in routes.items()
        for i, (name, x, y) in enumerate(stops)
    ]
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[LINE, X, Y])  # a stop without a line or a position cannot be drawn
lines = list(dict.fromkeys(df[LINE]))  # legend and colour order: the order the lines first appear
df = df.sort_values(STOP_ORDER, kind="stable")
df[STATION] = df[STATION].fillna("").astype(str)

# Equal x and y scales: one data unit is the same number of px on both axes
x_lo, x_hi = df[X].min() - 1.5, df[X].max() + 1.5
y_lo, y_hi = df[Y].min() - 1.0, df[Y].max() + 1.0
px_per_unit = min(VIEW_W / (x_hi - x_lo), VIEW_H / (y_hi - y_lo))
x_mid, y_mid = (x_lo + x_hi) / 2, (y_lo + y_hi) / 2
x_domain = [x_mid - VIEW_W / px_per_unit / 2, x_mid + VIEW_W / px_per_unit / 2]
y_domain = [y_mid - VIEW_H / px_per_unit / 2, y_mid + VIEW_H / px_per_unit / 2]
unit = 1 / px_per_unit  # one px in data units

# Shared track: every line on a segment gets a lateral slot, centred on the track
paths = {line: g[[X, Y]].to_numpy(float) for line, g in df.groupby(LINE, sort=False)}
segment_lines = {}
for line, pts in paths.items():
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        segment_lines.setdefault(tuple(sorted([tuple(a), tuple(b)])), []).append(line)


def segment_offset(a, b, line):
    """Lateral offset vector of a line on the segment a-b (shared normal for all its lines)."""
    key = tuple(sorted([tuple(a), tuple(b)]))
    p, q = np.array(key[0]), np.array(key[1])
    d = (q - p) / np.linalg.norm(q - p)
    on_track = segment_lines[key]
    slot = on_track.index(line) - (len(on_track) - 1) / 2
    return np.array([-d[1], d[0]]) * slot * (STROKE_PX + GAP_PX) * unit


# Offset polylines: mitre at bends, a right-angle step (hidden under the interchange) where slots change
drawn_rows, station_points = [], {}
for line, g in df.groupby(LINE, sort=False):
    pts = paths[line]
    offsets = [segment_offset(a, b, line) for a, b in zip(pts[:-1], pts[1:], strict=False)]
    seq = 0
    for i, (p, name) in enumerate(zip(pts, g[STATION], strict=False)):
        if i == 0 or i == len(pts) - 1:
            vertices = [p + offsets[0 if i == 0 else -1]]
        else:
            d1, d2 = pts[i] - pts[i - 1], pts[i + 1] - pts[i]
            o1, o2 = offsets[i - 1], offsets[i]
            if abs(d1[0] * d2[1] - d1[1] * d2[0]) < 1e-9:
                vertices = [p + o1] if np.allclose(o1, o2) else [p + o1, p + o2]
            else:
                t = np.linalg.solve(np.column_stack([d1, -d2]), o2 - o1)[0]
                vertices = [p + o1 + t * d1]
        for v in vertices:
            drawn_rows.append({"line": line, "seq": seq, "px": v[0], "py": v[1]})
            seq += 1
        if name:
            steps = [pts[k + 1] - pts[k] for k in (i - 1, i) if 0 <= k < len(pts) - 1]
            heading = sum(s / np.linalg.norm(s) for s in steps)
            info = station_points.setdefault(name, {"lines": [], "points": [], "heading": heading})
            info["lines"].append(line)
            info["points"].extend(p + offsets[k] for k in (i - 1, i) if 0 <= k < len(offsets))
drawn = pd.DataFrame(drawn_rows)

# Station marks: an interchange capsule spans its lines, a tick in the line colour marks the rest
centre_segments = [(np.array(k[0]), np.array(k[1])) for k in segment_lines]


def clearance(point):
    """Distance from a point to the nearest track centreline."""
    dists = []
    for a, b in centre_segments:
        t = np.clip(np.dot(point - a, b - a) / np.dot(b - a, b - a), 0, 1)
        dists.append(np.linalg.norm(point - (a + t * (b - a))))
    return min(dists)


directions = [
    np.array(v) / np.linalg.norm(v) for v in [(0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, -1), (-1, 1)]
]
text_h = LABEL_PX * 1.2 * unit
capsules, ticks, labels, boxes = [], [], [], []
# Interchanges choose their label side first: they have the most lines around them
for name, info in sorted(station_points.items(), key=lambda item: -len(set(item[1]["lines"]))):
    pts = np.array(info["points"])
    gaps = np.linalg.norm(pts[:, None] - pts[None, :], axis=2)
    i, j = np.unravel_index(np.argmax(gaps), gaps.shape)
    end_a, end_b = pts[i], pts[j] + (1e-4 * unit if gaps.max() < 1e-9 else 0)
    centre = (end_a + end_b) / 2
    interchange = len(set(info["lines"])) > 1
    if interchange:
        candidates, reach = directions, gaps.max() / 2 + (STROKE_PX / 2 + RING_PX + 6) * unit
    else:
        normal = np.array([-info["heading"][1], info["heading"][0]])
        side = max(directions, key=lambda d: np.dot(d, normal))  # snapped to the 45-degree grid
        candidates, reach = [side, -side], (STROKE_PX / 2 + TICK_PX + 3) * unit
    width = len(name) * LABEL_PX * (0.6 if interchange else 0.55) * unit
    best, best_score = None, -np.inf
    for d in candidates:
        anchor = centre + d * reach
        x0 = anchor[0] - (0 if d[0] > 0.3 else width if d[0] < -0.3 else width / 2)
        y0 = anchor[1] - (0 if d[1] > 0.3 else text_h if d[1] < -0.3 else text_h / 2)
        box = (x0, x0 + width, y0, y0 + text_h)
        samples = [np.array([x, y]) for x in (box[0], (box[0] + box[1]) / 2, box[1]) for y in (box[2], box[3])]
        score = min(min(clearance(s) for s in samples), 3 * text_h)
        if any(box[0] < b[1] and b[0] < box[1] and box[2] < b[3] and b[2] < box[3] for b in boxes):
            score -= 100
        if interchange:  # the name must read as its own symbol's, never as a neighbouring interchange's
            for other, other_info in station_points.items():
                if other != name and len(set(other_info["lines"])) > 1:
                    oc = np.mean(other_info["points"], axis=0)
                    nearest = np.array([np.clip(oc[0], box[0], box[1]), np.clip(oc[1], box[2], box[3])])
                    own = np.array([np.clip(centre[0], box[0], box[1]), np.clip(centre[1], box[2], box[3])])
                    if np.linalg.norm(nearest - oc) < 0.8 * np.linalg.norm(own - centre):
                        score -= 100
        if box[0] < x_domain[0] or box[1] > x_domain[1] or box[2] < y_domain[0] or box[3] > y_domain[1]:
            score -= 100
        if score > best_score + 1e-9:
            best, best_score, best_box = d, score, box
    boxes.append(best_box)
    anchor = centre + best * reach
    align = "center" if abs(best[0]) < 0.3 else ("left" if best[0] > 0 else "right")
    baseline = "middle" if abs(best[1]) < 0.3 else ("bottom" if best[1] > 0 else "top")
    labels.append(
        {"name": name, "lx": anchor[0], "ly": anchor[1], "align": align, "baseline": baseline, "hub": interchange}
    )
    if interchange:
        capsules.append({"name": name, "x1": end_a[0], "y1": end_a[1], "x2": end_b[0], "y2": end_b[1]})
    else:
        tip = centre + best * (STROKE_PX / 2 + TICK_PX) * unit
        ticks.append({"line": info["lines"][0], "x1": centre[0], "y1": centre[1], "x2": tip[0], "y2": tip[1]})
capsules, ticks, labels = pd.DataFrame(capsules), pd.DataFrame(ticks), pd.DataFrame(labels)

x_scale = alt.Scale(domain=x_domain, nice=False, zero=False)
y_scale = alt.Scale(domain=y_domain, nice=False, zero=False)
no_axis = {"axis": None, "title": None}
line_colour = alt.Color("line", type="nominal", sort=lines, scale=alt.Scale(domain=lines, range=IMPRINT_PALETTE))

tracks = (
    alt.Chart(drawn)
    .mark_line(strokeWidth=STROKE_PX, strokeCap="round", strokeJoin="round")
    .encode(
        x=alt.X("px", type="quantitative", scale=x_scale, **no_axis),
        y=alt.Y("py", type="quantitative", scale=y_scale, **no_axis),
        order=alt.Order("seq", type="quantitative"),
        color=line_colour.legend(
            title=LINE, orient="top-right", columns=2, symbolType="stroke", symbolStrokeWidth=STROKE_PX, symbolSize=500
        ),
        detail=alt.Detail("line", type="nominal"),
        tooltip=[alt.Tooltip("line", type="nominal", title=LINE)],
    )
)
tick_marks = (
    alt.Chart(ticks)
    .mark_rule(strokeWidth=STROKE_PX * 0.7, strokeCap="butt")
    .encode(
        x=alt.X("x1", type="quantitative", scale=x_scale, **no_axis),
        y=alt.Y("y1", type="quantitative", scale=y_scale, **no_axis),
        x2="x2",
        y2="y2",
        color=line_colour.legend(None),
    )
)
capsule_width = STROKE_PX + 4
capsule_ring = (
    alt.Chart(capsules)
    .mark_rule(strokeWidth=capsule_width + 2 * RING_PX, strokeCap="round", color=INK)
    .encode(
        x=alt.X("x1", type="quantitative", scale=x_scale, **no_axis),
        y=alt.Y("y1", type="quantitative", scale=y_scale, **no_axis),
        x2="x2",
        y2="y2",
    )
)
capsule_fill = capsule_ring.mark_rule(strokeWidth=capsule_width, strokeCap="round", color=PAGE_BG).encode(
    tooltip=[alt.Tooltip("name", type="nominal", title=STATION)]
)
name_layers = [
    alt.Chart(group)
    .mark_text(align=align, baseline=baseline, fontSize=LABEL_PX, fontWeight="bold" if hub else "normal", color=INK)
    .encode(
        x=alt.X("lx", type="quantitative", scale=x_scale, **no_axis),
        y=alt.Y("ly", type="quantitative", scale=y_scale, **no_axis),
        text=alt.Text("name", type="nominal"),
    )
    for (align, baseline, hub), group in labels.groupby(["align", "baseline", "hub"])
]

title = "Port Ardena Visitor Metro · network-metro-schematic · python · altair · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16
chart = (
    alt.layer(tracks, tick_marks, capsule_ring, capsule_fill, *name_layers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_size, anchor="start", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=8,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
