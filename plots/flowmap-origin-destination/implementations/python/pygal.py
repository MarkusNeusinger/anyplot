"""anyplot.ai
flowmap-origin-destination: Origin-Destination Flow Map
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-10
"""

import os
import sys
from itertools import pairwise


# Remove this script's directory from sys.path to prevent self-import
# (this file is named pygal.py, which shadows the installed pygal package)
_here = os.path.dirname(os.path.abspath(__file__))
while _here in sys.path:
    sys.path.remove(_here)
del _here

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp for marks (colored lines on the page), as (position, hex) stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants: map frame, tier widths and the unit of the flows
LAT_MIN, LAT_MAX = 35.0, 58.0
LON_MIN, LON_MAX = -12.0, 28.0
TIER_NAMES = ["Low", "Medium", "High"]
TIER_WIDTHS = [6, 14, 28]
FLOW_UNIT = "thousand TEU"

# Coastlines as (lon, lat) polylines: the basemap
coastlines = [
    # Iberian Peninsula
    [
        (-9.5, 37.0),
        (-9.2, 37.5),
        (-9.0, 38.0),
        (-9.0, 38.7),
        (-8.8, 39.5),
        (-8.5, 40.5),
        (-8.5, 42.0),
        (-5.0, 43.5),
        (-2.0, 43.5),
        (0.5, 43.0),
        (3.0, 42.5),
        (1.5, 41.5),
        (0.5, 40.5),
        (0.0, 39.5),
        (-0.5, 38.0),
        (-1.5, 37.5),
        (-5.0, 36.0),
        (-6.0, 36.2),
        (-9.5, 37.0),
    ],
    # Southern France + Italian Riviera + Adriatic
    [
        (3.0, 42.5),
        (4.5, 43.2),
        (6.0, 43.0),
        (7.5, 43.5),
        (9.5, 44.0),
        (10.5, 44.5),
        (12.0, 44.8),
        (13.5, 45.5),
        (13.0, 45.0),
        (12.5, 44.0),
        (14.0, 42.5),
        (15.5, 41.5),
        (16.0, 41.0),
    ],
    # Italian peninsula boot
    [
        (9.5, 44.0),
        (10.0, 43.5),
        (11.0, 42.0),
        (12.5, 41.0),
        (14.0, 40.0),
        (15.5, 39.5),
        (16.5, 38.5),
        (18.0, 40.0),
        (17.5, 40.5),
        (16.0, 41.0),
    ],
    # Greece and Aegean coast
    [
        (20.0, 40.0),
        (21.0, 39.0),
        (22.0, 37.5),
        (23.0, 38.0),
        (24.0, 38.5),
        (25.5, 39.0),
        (26.0, 40.0),
        (25.5, 41.0),
        (24.0, 41.5),
        (22.0, 41.0),
        (20.0, 40.0),
    ],
    # Northern European coast (France to Poland)
    [
        (-6.0, 50.0),
        (0.0, 50.5),
        (2.0, 51.0),
        (4.0, 52.0),
        (5.0, 53.0),
        (6.5, 53.5),
        (8.0, 54.0),
        (9.0, 54.5),
        (10.0, 55.0),
        (11.0, 55.5),
        (12.0, 56.0),
        (14.0, 55.5),
        (16.0, 55.5),
        (18.0, 55.0),
        (20.0, 54.5),
    ],
    # Great Britain
    [
        (-6.0, 50.0),
        (-5.0, 50.0),
        (-3.5, 50.5),
        (-2.0, 51.0),
        (-0.5, 51.5),
        (1.5, 51.5),
        (1.0, 52.5),
        (0.0, 53.0),
        (-2.0, 54.0),
        (-3.0, 54.0),
        (-4.0, 54.5),
        (-5.0, 55.0),
        (-5.5, 56.0),
        (-6.0, 56.0),
        (-5.5, 57.0),
        (-5.0, 58.0),
    ],
    # Ireland
    [
        (-10.0, 51.5),
        (-8.5, 51.5),
        (-6.0, 51.5),
        (-5.8, 52.5),
        (-6.0, 53.5),
        (-7.0, 54.5),
        (-8.0, 55.5),
        (-9.5, 55.0),
        (-10.0, 53.5),
        (-10.0, 51.5),
    ],
]

# Columns
ORIGIN_LAT = "origin_lat"  # role: latitude of the flow origin
ORIGIN_LON = "origin_lon"  # role: longitude of the flow origin
DEST_LAT = "dest_lat"  # role: latitude of the flow destination
DEST_LON = "dest_lon"  # role: longitude of the flow destination
FLOW = "flow"  # role: flow magnitude, drives arc width tier
ORIGIN_NAME = "origin_name"  # role: label of the origin port
DEST_NAME = "dest_name"  # role: label of the destination port

# Data: container trade flows between major European ports
ports = {
    "Rotterdam": (51.92, 4.48),
    "Hamburg": (53.55, 9.99),
    "Antwerp": (51.22, 4.40),
    "London": (51.51, -0.13),
    "Le Havre": (49.49, 0.11),
    "Barcelona": (41.39, 2.17),
    "Marseille": (43.30, 5.37),
    "Genoa": (44.41, 8.93),
    "Valencia": (39.47, -0.38),
    "Lisbon": (38.72, -9.14),
    "Piraeus": (37.94, 23.65),
    "Copenhagen": (55.68, 12.57),
    "Gdansk": (54.35, 18.65),
    "Dublin": (53.35, -6.26),
}
flow_pairs = [
    ("Rotterdam", "Hamburg", 850),
    ("Rotterdam", "Antwerp", 720),
    ("Rotterdam", "London", 680),
    ("Hamburg", "Copenhagen", 450),
    ("Hamburg", "Gdansk", 380),
    ("Antwerp", "Le Havre", 520),
    ("Le Havre", "Barcelona", 340),
    ("Barcelona", "Valencia", 420),
    ("Barcelona", "Marseille", 480),
    ("Marseille", "Genoa", 390),
    ("Genoa", "Barcelona", 360),
    ("Valencia", "Lisbon", 280),
    ("Lisbon", "Le Havre", 310),
    ("Piraeus", "Genoa", 290),
    ("Piraeus", "Marseille", 250),
    ("London", "Dublin", 410),
    ("Rotterdam", "Copenhagen", 370),
    ("Hamburg", "London", 320),
    ("Antwerp", "Barcelona", 260),
    ("Copenhagen", "Gdansk", 220),
]
df = pd.DataFrame(
    {
        ORIGIN_NAME: [o for o, _, _ in flow_pairs],
        DEST_NAME: [d for _, d, _ in flow_pairs],
        ORIGIN_LAT: [ports[o][0] for o, _, _ in flow_pairs],
        ORIGIN_LON: [ports[o][1] for o, _, _ in flow_pairs],
        DEST_LAT: [ports[d][0] for _, d, _ in flow_pairs],
        DEST_LON: [ports[d][1] for _, d, _ in flow_pairs],
        FLOW: [f for _, _, f in flow_pairs],
    }
)

# Ordered tiers take evenly spaced steps of the Imprint marks ramp, low to high
TIER_COLORS = [ramp_color(SEQ_MARKS, k / (len(TIER_NAMES) - 1)) for k in range(len(TIER_NAMES))]

# Style: INK_SOFT for the coastlines (neutral), the ramp steps for the tiers, then ochre for the ports
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(INK_SOFT, *TIER_COLORS, IMPRINT[3]),
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    font_family="sans-serif",
    stroke_width=2.5,
)

# Plot
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="flowmap-origin-destination · python · pygal · anyplot.ai",
    x_title="Longitude (°)",
    y_title="Latitude (°)",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=40,
    truncate_legend=-1,
    margin=60,
    margin_top=160,
    margin_bottom=130,
    margin_right=120,
    margin_left=120,
    range=(LAT_MIN, LAT_MAX),
    xrange=(LON_MIN, LON_MAX),
    show_dots=True,
    stroke=True,
    dots_size=16,
    tooltip_border_radius=10,
    show_x_guides=True,
    show_y_guides=True,
)

# Coastlines first (lowest z-order); a None point lifts the pen between segments
coastline_points = []
for segment in coastlines:
    for lon, lat in segment:
        coastline_points.append({"value": (lon, lat), "label": "Coastline"})
    coastline_points.append({"value": (None, None)})
chart.add(
    "Coastlines", coastline_points, stroke=True, show_dots=False, allow_interruptions=True, stroke_style={"width": 2}
)

# Tiers by flow magnitude: equal thirds of the flow range, drawn low to high so big flows end on top
edges = np.linspace(df[FLOW].min(), df[FLOW].max(), len(TIER_NAMES) + 1)
tier = np.clip(np.searchsorted(edges[1:-1], df[FLOW], side="right"), 0, len(TIER_NAMES) - 1)
for k, tier_name in enumerate(TIER_NAMES):
    arcs = []
    for row in df[tier == k].sort_values(FLOW).itertuples(index=False):
        o_lat, o_lon = getattr(row, ORIGIN_LAT), getattr(row, ORIGIN_LON)
        d_lat, d_lon = getattr(row, DEST_LAT), getattr(row, DEST_LON)
        label = f"{getattr(row, ORIGIN_NAME)} → {getattr(row, DEST_NAME)}: {getattr(row, FLOW):g} {FLOW_UNIT}"
        # Quadratic Bezier whose control point sits off the chord, so both ends are exact
        dx, dy = d_lon - o_lon, d_lat - o_lat
        length = np.hypot(dx, dy)
        offset = min(length * 0.2, 2.5)
        ctrl_lon = (o_lon + d_lon) / 2 - dy / length * offset
        ctrl_lat = (o_lat + d_lat) / 2 + dx / length * offset
        for t in np.linspace(0, 1, 21):
            lon = (1 - t) ** 2 * o_lon + 2 * (1 - t) * t * ctrl_lon + t**2 * d_lon
            lat = (1 - t) ** 2 * o_lat + 2 * (1 - t) * t * ctrl_lat + t**2 * d_lat
            arcs.append({"value": (lon, lat), "label": label})
        arcs.append({"value": (None, None)})
    lo = df.loc[tier == k, FLOW].min()
    hi = df.loc[tier == k, FLOW].max()
    chart.add(
        f"{tier_name} ({lo:g}–{hi:g} {FLOW_UNIT})",
        arcs,
        stroke=True,
        show_dots=False,
        allow_interruptions=True,
        stroke_style={"width": TIER_WIDTHS[k], "linecap": "round"},
    )

# Port cities last (on top of all arcs), each port once
port_names = pd.concat([df[ORIGIN_NAME], df[DEST_NAME]]).drop_duplicates()
city_points = [{"value": (ports[name][1], ports[name][0]), "label": name} for name in port_names]
chart.add("Port Cities", city_points, dots_size=18, stroke=False)

# Save: the arc translucency is injected through CSS because pygal exposes no stroke opacity
svg_str = chart.render().decode("utf-8")
# and the widths are restated because pygal's .reactive rule would flatten every path to one width
arc_css = "".join(
    f".serie-{i + 1}{{opacity:0.6;}}.serie-{i + 1} .reactive{{stroke-width:{TIER_WIDTHS[i]}px !important;}}"
    for i in range(len(TIER_NAMES))
)
svg_str = svg_str.replace("</style>", arc_css + "</style>", 1)
svg_out = svg_str.encode("utf-8")
cairosvg.svg2png(bytestring=svg_out, write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(svg_out)
