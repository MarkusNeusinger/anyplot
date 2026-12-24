""" anyplot.ai
map-street-network: City Street Network Map by Road Class
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: road classes from thin to wide (drawn in this order, so wider roads sit on top)
ROAD_WIDTHS = {"residential": 0.6, "tertiary": 1.3, "secondary": 2.3, "primary": 3.6}
# Area classes as quiet fills; semantic exception of the Imprint palette: water → blue, park → green
AREA_COLORS = {"water": IMPRINT_PALETTE[2], "park": IMPRINT_PALETTE[0]}
AREA_OPACITY = 0.30 if THEME == "light" else 0.38

# Columns: set these to your table's column names
FEATURE_ID = "Feature id"  # role: feature_id
VERTEX_ORDER = "Vertex order"  # role: vertex_order
X_M = "East (m)"  # role: x_m
Y_M = "North (m)"  # role: y_m
FEATURE_CLASS = "Feature class"  # role: feature_class

# Data: an invented university town of 3 km by 3 km; replace with your own table, for example df = pd.read_csv("streets.csv")
rng = np.random.default_rng(42)
side = 3000.0
center = np.array([1750.0, 1600.0])  # middle of the old town
ring_r = 500.0  # ring road around the old town
river_half_width = 60.0
parks = [((1440, 2450), 230, 160, 0.4), ((2330, 2290), 190, 230, -0.3), ((2030, 850), 210, 150, 0.2)]


def river_x(y):
    return 820 + 150 * np.sin(y / 520 + 0.6)


def in_park(p):
    for (cx, cy), rx, ry, rot in parks:
        u = (p[0] - cx) * np.cos(rot) + (p[1] - cy) * np.sin(rot)
        v = -(p[0] - cx) * np.sin(rot) + (p[1] - cy) * np.cos(rot)
        if (u / rx) ** 2 + (v / ry) ** 2 < 1.12:
            return True
    return False


features = []  # (class, [(x, y), ...])

# River as one polygon: west bank northwards, east bank back south
bank_y = np.linspace(-40, side + 40, 60)
features.append(
    (
        "water",
        [(river_x(y) - river_half_width, y) for y in bank_y]
        + [(river_x(y) + river_half_width, y) for y in bank_y[::-1]],
    )
)

# Parks as slightly irregular ovals
theta = np.linspace(0, 2 * np.pi, 40, endpoint=False)
for (cx, cy), rx, ry, rot in parks:
    wobble = 1 + 0.06 * np.sin(3 * theta + rot * 5)
    u, v = rx * wobble * np.cos(theta), ry * wobble * np.sin(theta)
    features.append(
        ("park", list(zip(cx + u * np.cos(rot) - v * np.sin(rot), cy + u * np.sin(rot) + v * np.cos(rot), strict=True)))
    )

# Ring road, closed on its first vertex
ring_t = np.linspace(0, 2 * np.pi, 40)
features.append(
    ("secondary", list(zip(center[0] + ring_r * np.cos(ring_t), center[1] + ring_r * np.sin(ring_t), strict=True)))
)

# Radial main roads from the middle of the old town to the edge, gently bent; two cross the river
for k, angle in enumerate(np.radians([15, 80, 145, 200, 260, 325])):
    direction = np.array([np.cos(angle), np.sin(angle)])
    normal = np.array([-direction[1], direction[0]])
    reach = min(
        (side - center[0]) / direction[0] if direction[0] > 0 else -center[0] / direction[0],
        (side - center[1]) / direction[1] if direction[1] > 0 else -center[1] / direction[1],
    )
    steps = np.linspace(0, reach, int(reach // 120) + 2)
    bend = 22 * np.sin(steps / 380 + k) * (steps / reach)
    features.append(("primary", [tuple(center + t * direction + b * normal) for t, b in zip(steps, bend, strict=True)]))

# Three districts on lattices: a rectangular grid east of the river, a tilted grid on the west bank,
# and short, bent streets of the old town inside the ring (index, keep rule, edge share, block run, class steps)
tilt = np.radians(-14)
old_tilt = 0.35
districts = [
    (
        {(i, j): (50.0 + 100 * i, 50.0 + 100 * j) for i in range(30) for j in range(30)},
        lambda p: p[0] > river_x(p[1]) + river_half_width + 30 and np.hypot(*(p - center)) > ring_r + 20,
        1.0,
        6,
        (4, 12),
    ),
    (
        {
            (i, j): (
                300 + 105 * (i * np.cos(tilt) - j * np.sin(tilt)),
                1500 + 105 * (i * np.sin(tilt) + j * np.cos(tilt)),
            )
            for i in range(-12, 13)
            for j in range(-18, 19)
        },
        lambda p: 30 < p[0] < river_x(p[1]) - river_half_width - 30 and 30 < p[1] < side - 30,
        1.0,
        5,
        (4, 0),
    ),
    (
        {
            (i, j): (
                center[0] + 78 * (i * np.cos(old_tilt) - j * np.sin(old_tilt)) + rng.normal(0, 14),
                center[1] + 78 * (i * np.sin(old_tilt) + j * np.cos(old_tilt)) + rng.normal(0, 14),
            )
            for i in range(-8, 9)
            for j in range(-8, 9)
        },
        lambda p: np.hypot(*(p - center)) < ring_r - 25,
        0.8,
        2,
        (5, 0),
    ),
]
for pos, keep_node, edge_share, run_len, (tertiary_step, secondary_step) in districts:
    nodes = {key: np.array(p) for key, p in pos.items() if keep_node(np.array(p)) and not in_park(p)}
    for axis in (0, 1):
        for line in sorted({key[1 - axis] for key in nodes}):
            if secondary_step and line % secondary_step == secondary_step // 2:
                road_class = "secondary"
            elif line % tertiary_step == 1:
                road_class = "tertiary"
            else:
                road_class = "residential"
            keys = sorted((key for key in pos if key[1 - axis] == line), key=lambda key: key[axis])
            run, last = [], None
            for key in keys + [None]:
                prev = run[-1] if run else None
                linked = (
                    key in nodes
                    and prev is not None
                    and not in_park((nodes[prev] + nodes[key]) / 2)
                    and rng.random() < edge_share
                )
                if not linked:
                    for start in range(0, len(run) - 1, run_len):
                        features.append((road_class, [tuple(nodes[k]) for k in run[start : start + run_len + 1]]))
                    run = []
                if key in nodes:
                    run.append(key)
                # Streets that run into the ring road meet it on a shared vertex
                if key in nodes and last in pos and last not in nodes:
                    pairs = [(nodes[key], np.array(pos[last]))]
                elif last in nodes and key in pos and key not in nodes:
                    pairs = [(nodes[last], np.array(pos[key]))]
                else:
                    pairs = []
                last = key
                for p, q in pairs:
                    f, d = p - center, 2 * (q - p)  # look up to two blocks ahead for the ring
                    a, b, c = d @ d, 2 * f @ d, f @ f - ring_r**2
                    roots = (
                        [(-b + s * np.sqrt(b * b - 4 * a * c)) / (2 * a) for s in (-1, 1)] if b * b > 4 * a * c else []
                    )
                    hits = [t for t in roots if 0 < t <= 1]
                    if hits and not in_park(p + min(hits) * d):
                        features.append((road_class, [tuple(p), tuple(p + min(hits) * d)]))

df = pd.DataFrame(
    [
        {FEATURE_ID: 1000 + k, VERTEX_ORDER: v, X_M: round(float(x), 1), Y_M: round(float(y), 1), FEATURE_CLASS: cls}
        for k, (cls, pts) in enumerate(features)
        for v, (x, y) in enumerate(pts)
    ]
)

# Plot: reads only df and the constants above
road_order = list(ROAD_WIDTHS)
areas, roads = [], []
for (fid, cls), shape in df.sort_values(VERTEX_ORDER).groupby([FEATURE_ID, FEATURE_CLASS], sort=False):
    pts = shape[[X_M, Y_M]].dropna().to_numpy().tolist()
    if len(pts) < 2:
        continue
    if cls in AREA_COLORS:
        areas.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [pts + pts[:1]]},
                "properties": {"cls": cls, "id": int(fid)},
            }
        )
    else:
        rank = road_order.index(cls) if cls in ROAD_WIDTHS else -1
        roads.append(
            {
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": pts},
                "properties": {"cls": cls, "id": int(fid), "rank": rank},
            }
        )
roads.sort(key=lambda feature: feature["properties"]["rank"])  # wider classes on top

road_domain = sorted(
    {f["properties"]["cls"] for f in roads}, key=lambda c: -road_order.index(c) if c in ROAD_WIDTHS else 1
)
area_domain = sorted({f["properties"]["cls"] for f in areas}, key=list(AREA_COLORS).index)
min_width = min(ROAD_WIDTHS.values())

projection = {"type": "identity", "reflectY": True}  # one metre east = one metre north

area_layer = (
    alt.Chart(alt.Data(values=areas))
    .mark_geoshape(strokeWidth=0, fillOpacity=AREA_OPACITY)
    .encode(
        fill=alt.Fill(
            "properties.cls",
            type="nominal",
            title="Areas",
            scale=alt.Scale(domain=area_domain, range=[AREA_COLORS[c] for c in area_domain]),
            legend=alt.Legend(symbolType="square", symbolSize=260, symbolOpacity=AREA_OPACITY + 0.2, orient="right"),
        ),
        tooltip=[alt.Tooltip("properties.cls", type="nominal", title=FEATURE_CLASS)],
    )
    .project(**projection)
)

road_layer = (
    alt.Chart(alt.Data(values=roads))
    .mark_geoshape(filled=False, stroke=INK, strokeCap="round", strokeJoin="round")
    .encode(
        strokeWidth=alt.StrokeWidth(
            "properties.cls",
            type="nominal",
            title="Road class",
            scale=alt.Scale(
                type="ordinal", domain=road_domain, range=[ROAD_WIDTHS.get(c, min_width) for c in road_domain]
            ),
            legend=alt.Legend(symbolType="stroke", symbolStrokeColor=INK, symbolSize=420, orient="right"),
        ),
        tooltip=[
            alt.Tooltip("properties.cls", type="nominal", title=FEATURE_CLASS),
            alt.Tooltip("properties.id", type="quantitative", title=FEATURE_ID),
        ],
    )
    .project(**projection)
)

# Scale bar below the map: a round 1-2-5 length of about a fifth of the width
x_min, x_max = df[X_M].min(), df[X_M].max()
y_min, y_max = df[Y_M].min(), df[Y_M].max()
raw = (x_max - x_min) / 5
magnitude = 10 ** np.floor(np.log10(raw))
bar_len = max(m for m in (1, 2, 5, 10) if m * magnitude <= raw) * magnitude
bar_label = f"{bar_len / 1000:g} km" if bar_len >= 1000 else f"{bar_len:g} m"
bar_y = y_min - 0.045 * (y_max - y_min)
tick = 0.012 * (y_max - y_min)
bar_x0 = x_min
scale_bar = (
    alt.Chart(
        alt.Data(
            values=[
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "MultiLineString",
                        "coordinates": [
                            [[bar_x0, bar_y], [bar_x0 + bar_len, bar_y]],
                            [[bar_x0, bar_y - tick], [bar_x0, bar_y + tick]],
                            [[bar_x0 + bar_len, bar_y - tick], [bar_x0 + bar_len, bar_y + tick]],
                        ],
                    },
                    "properties": {},
                }
            ]
        )
    )
    .mark_geoshape(filled=False, stroke=INK, strokeWidth=2.2, strokeCap="round")
    .project(**projection)
)
scale_text = (
    alt.Chart(alt.Data(values=[{"lon": bar_x0 + bar_len + 0.02 * (x_max - x_min), "lat": bar_y, "label": bar_label}]))
    .mark_text(align="left", baseline="middle", fontSize=12, color=INK)
    .encode(
        longitude=alt.Longitude("lon", type="quantitative"),
        latitude=alt.Latitude("lat", type="quantitative"),
        text=alt.Text("label", type="nominal"),
    )
    .project(**projection)
)

# Style
title = "Invented University Town · map-street-network · python · altair · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16
chart = (
    alt.layer(area_layer, road_layer, scale_bar, scale_text)
    .resolve_legend(fill="independent", strokeWidth="independent")
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            subtitle="An invented town drawn from a fixed random seed: no real streets, river or parks",
            fontSize=title_size,
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            anchor="start",
            offset=10,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK, fontWeight="bold")
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=10,
        cornerRadius=4,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=12,
        rowPadding=8,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
