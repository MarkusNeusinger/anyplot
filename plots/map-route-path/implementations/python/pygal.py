"""anyplot.ai
map-route-path: Route Path Map
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored lines on the page)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
N_SEGMENTS = 5  # the route is split into this many equal time classes
TICK_STEP_LON = 0.02  # degrees between round longitude ticks
TICK_STEP_LAT = 0.01  # degrees between round latitude ticks
HATCH_STEP = 0.00015  # degrees between the lines that fill park and water
MAP_LON = (-74.005, -73.935)  # extent of the basemap below: the view of the map
MAP_LAT = (40.735, 40.805)

# Basemap geometry (lon, lat), free official data, simplified to a few hundred points:
# Central Park boundary from NYC Open Data "Parks Properties" (NYC Parks), the park's ponds
# and reservoir from US Census Bureau TIGERweb areal hydrography, main streets from the
# NYC Open Data "Centerline" (street priority C).
PARK_RING = [
    (-73.9577, 40.8003),
    (-73.9583, 40.8001),
    (-73.9813, 40.7686),
    (-73.9811, 40.7683),
    (-73.9811, 40.768),
    (-73.9736, 40.7648),
    (-73.9734, 40.7651),
    (-73.9731, 40.7652),
    (-73.9727, 40.7651),
    (-73.9496, 40.7966),
    (-73.9499, 40.7967),
    (-73.9499, 40.797),
    (-73.9577, 40.8003),
]
WATER_RINGS = [
    [
        (-73.9543, 40.797),
        (-73.9539, 40.7967),
        (-73.9526, 40.797),
        (-73.9522, 40.7969),
        (-73.9523, 40.7965),
        (-73.9518, 40.7961),
        (-73.952, 40.7957),
        (-73.9515, 40.7953),
        (-73.9519, 40.7948),
        (-73.9518, 40.7947),
        (-73.9515, 40.7948),
        (-73.9515, 40.7951),
        (-73.9508, 40.7953),
        (-73.9502, 40.7964),
        (-73.9505, 40.7969),
        (-73.9514, 40.7969),
        (-73.9522, 40.7975),
        (-73.9531, 40.7977),
        (-73.9541, 40.7975),
        (-73.9543, 40.797),
    ],
    [
        (-73.9736, 40.7771),
        (-73.9735, 40.7748),
        (-73.9734, 40.7746),
        (-73.9731, 40.7746),
        (-73.9731, 40.7752),
        (-73.973, 40.7753),
        (-73.9716, 40.7756),
        (-73.971, 40.7752),
        (-73.9711, 40.7747),
        (-73.9703, 40.7744),
        (-73.9687, 40.775),
        (-73.9685, 40.7753),
        (-73.9689, 40.7754),
        (-73.9702, 40.7749),
        (-73.9695, 40.776),
        (-73.9701, 40.7758),
        (-73.9715, 40.7759),
        (-73.9707, 40.7774),
        (-73.9705, 40.7774),
        (-73.9698, 40.7771),
        (-73.9704, 40.7775),
        (-73.9709, 40.7774),
        (-73.9712, 40.7776),
        (-73.9711, 40.778),
        (-73.9713, 40.7779),
        (-73.9713, 40.7783),
        (-73.9709, 40.779),
        (-73.971, 40.7792),
        (-73.972, 40.7785),
        (-73.9723, 40.7784),
        (-73.9728, 40.7778),
        (-73.9724, 40.7777),
        (-73.9725, 40.7774),
        (-73.9729, 40.7774),
        (-73.9728, 40.7776),
        (-73.9732, 40.7778),
        (-73.9736, 40.7771),
    ],
    [
        (-73.9759, 40.7666),
        (-73.9756, 40.7657),
        (-73.9747, 40.7655),
        (-73.9741, 40.7652),
        (-73.9738, 40.7654),
        (-73.9738, 40.7658),
        (-73.9735, 40.7662),
        (-73.9737, 40.7664),
        (-73.9735, 40.7666),
        (-73.9738, 40.7672),
        (-73.974, 40.7671),
        (-73.9744, 40.7674),
        (-73.9741, 40.767),
        (-73.9746, 40.7657),
        (-73.9756, 40.7662),
        (-73.9757, 40.7668),
        (-73.9759, 40.7666),
    ],
    [
        (-73.9618, 40.7947),
        (-73.9616, 40.7945),
        (-73.9612, 40.7944),
        (-73.9606, 40.7945),
        (-73.9604, 40.7944),
        (-73.9595, 40.7947),
        (-73.9607, 40.795),
        (-73.961, 40.7948),
        (-73.9616, 40.7949),
        (-73.9618, 40.7947),
    ],
    [
        (-73.9677, 40.774),
        (-73.9675, 40.7736),
        (-73.967, 40.7738),
        (-73.9667, 40.7742),
        (-73.9667, 40.7747),
        (-73.9669, 40.7748),
        (-73.9675, 40.7744),
        (-73.9677, 40.774),
    ],
    [
        (-73.9668, 40.785),
        (-73.9666, 40.7847),
        (-73.9655, 40.7841),
        (-73.964, 40.7837),
        (-73.9625, 40.7821),
        (-73.9612, 40.7822),
        (-73.9594, 40.7841),
        (-73.9577, 40.7862),
        (-73.9577, 40.7872),
        (-73.9574, 40.7881),
        (-73.9574, 40.7886),
        (-73.9579, 40.7888),
        (-73.9593, 40.7885),
        (-73.9611, 40.7888),
        (-73.9627, 40.7882),
        (-73.9654, 40.7882),
        (-73.9662, 40.7876),
        (-73.9664, 40.7872),
        (-73.9668, 40.785),
    ],
]
STREETS = [
    [(-73.9998, 40.7434), (-73.9821, 40.7678)],
    [(-73.9747, 40.7378), (-73.9743, 40.7379), (-73.9735, 40.739), (-73.9727, 40.7422), (-73.9722, 40.7433)],
    [
        (-73.9534, 40.7637),
        (-73.9484, 40.7696),
        (-73.9467, 40.7714),
        (-73.945, 40.7726),
        (-73.9431, 40.7749),
        (-73.9426, 40.7759),
        (-73.9426, 40.7767),
        (-73.9439, 40.7801),
        (-73.9442, 40.7822),
        (-73.9434, 40.7836),
        (-73.9404, 40.7853),
    ],
    [
        (-73.9716, 40.7439),
        (-73.9702, 40.7457),
        (-73.9692, 40.7466),
        (-73.9623, 40.7547),
        (-73.9607, 40.756),
        (-73.9579, 40.7597),
        (-73.9559, 40.7613),
    ],
    [
        (-73.9619, 40.7551),
        (-73.9651, 40.7518),
        (-73.9715, 40.7443),
        (-73.9709, 40.7452),
        (-73.9685, 40.7479),
        (-73.9685, 40.7482),
    ],
    [(-73.9748, 40.7354), (-73.9748, 40.7366), (-73.9732, 40.7391), (-73.9721, 40.7432)],
    [
        (-73.9619, 40.7552),
        (-73.9609, 40.756),
        (-73.958, 40.7596),
        (-73.9544, 40.7625),
        (-73.948, 40.7698),
        (-73.945, 40.7725),
        (-73.9429, 40.7748),
        (-73.9425, 40.7757),
        (-73.9425, 40.7767),
        (-73.9438, 40.7801),
        (-73.9441, 40.782),
        (-73.9437, 40.7831),
        (-73.9421, 40.7843),
    ],
    [(-73.9941, 40.7353), (-73.9446, 40.8032)],
    [(-73.9817, 40.7684), (-73.9583, 40.8004)],
    [(-73.9997, 40.7386), (-73.9791, 40.7669)],
    [(-73.9857, 40.7382), (-73.9402, 40.8006)],
    [(-73.9999, 40.7484), (-73.9848, 40.7692)],
    [(-73.9558, 40.7879), (-73.9447, 40.7833)],
    [(-73.9985, 40.735), (-73.9762, 40.7657)],
    [(-73.974, 40.763), (-73.9942, 40.7715)],
    [
        (-73.9873, 40.781),
        (-73.9837, 40.7859),
        (-73.9821, 40.7894),
        (-73.9807, 40.7917),
        (-73.9795, 40.7933),
        (-73.9763, 40.7961),
        (-73.9758, 40.7968),
        (-73.9749, 40.7992),
    ],
    [(-73.9827, 40.7886), (-73.9818, 40.7905), (-73.9802, 40.7927), (-73.9765, 40.7963), (-73.9751, 40.7992)],
    [(-73.9874, 40.7811), (-73.9838, 40.7859), (-73.9814, 40.791), (-73.9798, 40.7931), (-73.9785, 40.7945)],
    [(-73.9466, 40.7949), (-73.9401, 40.8038)],
    [(-73.9754, 40.7553), (-73.949, 40.7917)],
    [(-73.9757, 40.7546), (-73.9403, 40.8031)],
    [(-73.9822, 40.7458), (-73.978, 40.7514)],
    [(-73.9858, 40.7352), (-73.94, 40.798)],
    [(-73.9876, 40.7704), (-73.9623, 40.805)],
    [
        (-73.9823, 40.7682),
        (-73.9822, 40.7685),
        (-73.9823, 40.7739),
        (-73.9822, 40.778),
        (-73.9809, 40.7825),
        (-73.9801, 40.7839),
        (-73.976, 40.789),
        (-73.9686, 40.7992),
        (-73.9681, 40.8006),
        (-73.9678, 40.8028),
        (-73.9662, 40.805),
    ],
    [(-73.9817, 40.7684), (-73.982, 40.7688), (-73.982, 40.7781)],
    [(-73.9851, 40.7594), (-73.9845, 40.7608), (-73.9825, 40.764), (-73.982, 40.7655), (-73.9818, 40.7677)],
    [
        (-73.9816, 40.7795),
        (-73.9804, 40.7831),
        (-73.9758, 40.7889),
        (-73.9684, 40.7991),
        (-73.9679, 40.8005),
        (-73.9675, 40.8029),
        (-73.966, 40.805),
    ],
    [(-73.9848, 40.7692), (-73.9611, 40.8018)],
    [(-73.9827, 40.7354), (-73.9401, 40.7938)],
    [(-73.988, 40.7409), (-73.9412, 40.805)],
    [(-73.9647, 40.7917), (-73.975, 40.796)],
    [(-73.9604, 40.7815), (-73.9448, 40.7749)],
    [(-73.976, 40.7762), (-73.987, 40.7807)],
    [(-73.9693, 40.7853), (-73.9804, 40.7899)],
    [(-73.974, 40.763), (-73.9607, 40.7574)],
    [(-73.967, 40.7725), (-73.9538, 40.7669)],
    [(-73.9637, 40.777), (-73.9481, 40.7704)],
]

# Columns: set these to your table's column names
LON = "Longitude (degrees)"  # role: lon
LAT = "Latitude (degrees)"  # role: lat
MINUTES = "Elapsed time (min)"  # role: timestamp

# Data: replace this block with your own table, for example df = pd.read_csv("track.csv")
# Simulated hiking trail GPS track (Central Park loop, NYC), 100 waypoints over 3.5 hours
np.random.seed(42)
n_points = 100
t = np.linspace(0, 2 * np.pi, n_points)
# The loop follows the park's long axis, which runs north-east by about 29 degrees; its extent
# is in degrees of latitude, and the longitude is divided by cos(latitude) to give true ground width
axis_angle = np.radians(29)
half_long, half_short = 0.0150, 0.0032  # about 1.7 km and 0.35 km
along = half_long * np.cos(t) * (1 + 0.08 * np.sin(2 * t))
across = half_short * np.sin(t)
east = along * np.sin(axis_angle) + across * np.cos(axis_angle)
north = along * np.cos(axis_angle) - across * np.sin(axis_angle)
base_lon = -73.9652 + east / np.cos(np.radians(40.7826))
base_lat = 40.7826 + north
df = pd.DataFrame(
    {
        LON: base_lon + np.random.normal(0, 0.0005, n_points),
        LAT: base_lat + np.random.normal(0, 0.0003, n_points),
        MINUTES: np.linspace(0, 210, n_points),
    }
)

# Plot: reads only df and the constants above
lon = df[LON].to_numpy()
lat = df[LAT].to_numpy()
minutes = df[MINUTES].to_numpy()
n_rows = len(df)

# True map shape: one degree of longitude is cos(latitude) as wide as one degree of latitude,
# so the x axis carries longitude scaled by that factor and its ticks name the real longitudes
scale = math.cos(math.radians(lat.mean()))


def project(points):
    """Map (lon, lat) pairs to the chart's plane, the longitude scaled to true ground width."""
    return [(lo * scale, la) for lo, la in points]


def hatch(rings):
    """Horizontal lines that fill the rings (even-odd rule); None breaks the line between runs."""
    out = []
    for y in np.arange(MAP_LAT[0], MAP_LAT[1], HATCH_STEP):
        crossings = sorted(
            x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            for ring in rings
            for (x0, y0), (x1, y1) in pairwise(ring)
            if (y0 <= y < y1) or (y1 <= y < y0)
        )
        for left, right in zip(crossings[0::2], crossings[1::2], strict=False):
            out += [(left, y), (right, y), None]
    return out


def clock(minute):
    """Elapsed minutes as h:mm."""
    return f"{int(minute) // 60}:{int(minute) % 60:02d}"


def quiet(color, share):
    """The color at the given share over the page background, so the basemap stays under the route."""
    return ramp_color([(0.0, PAGE_BG), (1.0, color)], share)


# Series colors in the order the series are added: basemap, time classes, markers
segment_colors = [ramp_color(SEQ_MARKS, i / (N_SEGMENTS - 1)) for i in range(N_SEGMENTS)]
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(
        quiet(IMPRINT_PALETTE[7], 0.30),
        quiet(IMPRINT_PALETTE[2], 0.6),
        quiet(INK_MUTED, 0.3),
        *segment_colors,
        IMPRINT_PALETTE[0],
        IMPRINT_PALETTE[1],
    ),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=8,
    stroke_opacity="1",
)

# The XY chart plots the scaled longitude against latitude, limits and round ticks from the map extent
x_lo, x_hi = MAP_LON[0] * scale, MAP_LON[1] * scale
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="map-route-path · python · pygal · anyplot.ai",
    x_title=LON,
    y_title=LAT,
    xrange=(x_lo, x_hi),
    range=MAP_LAT,
    show_dots=False,
    show_x_guides=True,
    show_y_guides=True,
    legend_box_size=32,
    truncate_legend=-1,
    truncate_label=-1,
    allow_interruptions=True,
    margin=40,
)
chart.x_labels = [
    {"value": lo * scale, "label": f"{lo:.2f}"}
    for lo in np.arange(math.ceil(MAP_LON[0] / TICK_STEP_LON) * TICK_STEP_LON, MAP_LON[1], TICK_STEP_LON)
]
chart.y_labels = [
    {"value": la, "label": f"{la:.2f}"}
    for la in np.arange(math.ceil(MAP_LAT[0] / TICK_STEP_LAT) * TICK_STEP_LAT, MAP_LAT[1], TICK_STEP_LAT)
]

# Basemap, quiet and under the route: water, park and main streets
chart.add("Park (NYC Parks)", hatch([project(PARK_RING)]), stroke_style={"width": 6, "linecap": "butt"})
chart.add(
    "Water (US Census)", hatch([project(ring) for ring in WATER_RINGS]), stroke_style={"width": 6, "linecap": "butt"}
)
street_points = []
for street in STREETS:
    street_points += [*project(street), None]
chart.add("Main streets (NYC)", street_points, stroke_style={"width": 3, "linecap": "round", "linejoin": "round"})

# Route: one series per time class, joined at the shared waypoint; the dots are invisible and carry the tooltip
bounds = np.linspace(0, n_rows - 1, N_SEGMENTS + 1).round().astype(int)
for i in range(N_SEGMENTS):
    start_idx, end_idx = bounds[i], bounds[i + 1]
    segment_data = [
        {
            "value": (float(lon[j] * scale), float(lat[j])),
            "label": f"Waypoint {j + 1}",
            "formatter": lambda _, j=j: f"{clock(minutes[j])} h · Lon {lon[j]:.4f}°, Lat {lat[j]:.4f}°",
            "node": {"r": 14, "opacity": 0},
        }
        for j in range(start_idx, end_idx + 1)
    ]
    chart.add(
        f"{clock(minutes[start_idx])}–{clock(minutes[end_idx])} h",
        segment_data,
        show_dots=True,
        stroke_style={"width": 9, "linecap": "round", "linejoin": "round"},
    )

# START marker: the larger dot, so the FINISH dot drawn on top stays visible (a closed loop ends where it began)
chart.add(
    "START",
    [
        {
            "value": (float(lon[0] * scale), float(lat[0])),
            "label": "Trail head",
            "formatter": lambda _: f"{clock(minutes[0])} h · Lon {lon[0]:.4f}°, Lat {lat[0]:.4f}°",
        }
    ],
    dots_size=30,
    stroke=False,
    show_dots=True,
)

# FINISH marker: a smaller dot in the second palette color
chart.add(
    "FINISH",
    [
        {
            "value": (float(lon[-1] * scale), float(lat[-1])),
            "label": "Trail end",
            "formatter": lambda _: f"{clock(minutes[-1])} h · Lon {lon[-1]:.4f}°, Lat {lat[-1]:.4f}°",
        }
    ],
    dots_size=14,
    stroke=False,
    show_dots=True,
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
