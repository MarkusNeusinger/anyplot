""" anyplot.ai
flowmap-origin-destination: Origin-Destination Flow Map
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-10
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_polygon,
    geom_text,
    ggplot,
    guides,
    labs,
    scale_alpha_identity,
    scale_color_gradientn,
    scale_size_identity,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
OCEAN_BG = "#DDE9F2" if THEME == "light" else "#111A22"
LAND_FILL = "#D0CCC4" if THEME == "light" else "#262622"
LAND_COLOR = "#AEA9A1" if THEME == "light" else "#5A5A52"

# Imprint continuous ramp for marks (lines on a basemap), low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
CURVE_BEND = 0.25  # arc control point offset, as a share of the origin-destination distance
CURVE_POINTS = 40  # points per drawn arc
WIDTH_MIN, WIDTH_MAX = 0.3, 2.5  # arc line width range, proportional to flow
ALPHA_LOW, ALPHA_HIGH = 1.0, 0.55  # opacity falls from 1 at the lowest flow to 0.55 at the highest
LABEL_CLUSTER_DEG = 15  # cities closer than this share one stacked label column
LABEL_STEP_DEG = 5.5  # vertical gap between stacked labels
LABEL_SHIFT = {"Cairo": (-6.0, 5.0), "Mumbai": (-6.0, -5.5)}  # (lon, lat) shift of a label from its default spot
# Simplified continent outlines (lon list, lat list) for the basemap
CONTINENTS = {
    "N. America": (
        [-170, -168, -140, -125, -124, -117, -105, -97, -82, -77, -68, -55, -52, -80, -87, -97, -105, -125, -145, -165],
        [60, 65, 70, 55, 48, 33, 25, 26, 25, 35, 45, 48, 45, 27, 30, 20, 22, 50, 60, 55],
    ),
    "S. America": (
        [-80, -68, -60, -50, -35, -40, -50, -55, -68, -72, -75, -80, -82],
        [10, 12, 5, 0, -5, -22, -35, -52, -55, -18, -5, 0, 8],
    ),
    "Europe": (
        [-10, 0, 10, 20, 30, 40, 50, 60, 50, 35, 25, 20, 10, 0, -10],
        [35, 37, 36, 35, 35, 40, 45, 55, 70, 70, 70, 65, 60, 50, 40],
    ),
    "Africa": ([-17, -5, 10, 35, 50, 52, 43, 35, 30, 15, 0, -17], [15, 37, 37, 32, 12, 0, -25, -35, -35, -25, 5, 20]),
    "Asia": (
        [60, 80, 100, 120, 140, 145, 140, 130, 105, 100, 80, 60, 45, 30, 25, 30, 35, 50],
        [55, 70, 75, 70, 55, 45, 35, 30, 0, 5, 10, 25, 30, 35, 42, 55, 70, 70],
    ),
    "Australia": ([113, 125, 135, 145, 152, 150, 140, 130, 115], [-22, -15, -12, -15, -25, -38, -38, -33, -35]),
}

# Columns: set these to your table's column names
ORIGIN = "Origin"  # role: origin_name
DEST = "Destination"  # role: dest_name
ORIGIN_LAT = "Origin latitude (°)"  # role: origin_lat
ORIGIN_LON = "Origin longitude (°)"  # role: origin_lon
DEST_LAT = "Destination latitude (°)"  # role: dest_lat
DEST_LON = "Destination longitude (°)"  # role: dest_lon
FLOW = "Annual migrants (k)"  # role: flow

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
city_coords = {
    "New York": (40.71, -74.01),
    "London": (51.51, -0.13),
    "Paris": (48.85, 2.35),
    "Dubai": (25.20, 55.27),
    "Sydney": (-33.87, 151.21),
    "Toronto": (43.65, -79.38),
    "Singapore": (1.35, 103.82),
    "Tokyo": (35.68, 139.69),
    "São Paulo": (-23.55, -46.63),
    "Mumbai": (19.08, 72.88),
    "Lagos": (6.45, 3.40),
    "Cairo": (30.04, 31.24),
    "Berlin": (52.52, 13.40),
    "Los Angeles": (34.05, -118.24),
}
migrations = [
    ("Mumbai", "Dubai", 142),
    ("Lagos", "London", 98),
    ("São Paulo", "New York", 85),
    ("Cairo", "Dubai", 78),
    ("Tokyo", "Los Angeles", 72),
    ("London", "Sydney", 68),
    ("Mumbai", "London", 65),
    ("New York", "Toronto", 60),
    ("Paris", "London", 55),
    ("Singapore", "Sydney", 48),
    ("Lagos", "Paris", 44),
    ("Berlin", "London", 40),
    ("Cairo", "London", 38),
    ("Tokyo", "Sydney", 35),
    ("Mumbai", "Singapore", 32),
    ("São Paulo", "London", 30),
    ("Lagos", "Dubai", 27),
    ("Toronto", "London", 24),
]
df = pd.DataFrame(
    {
        ORIGIN: [o for o, _, _ in migrations],
        DEST: [d for _, d, _ in migrations],
        ORIGIN_LAT: [city_coords[o][0] for o, _, _ in migrations],
        ORIGIN_LON: [city_coords[o][1] for o, _, _ in migrations],
        DEST_LAT: [city_coords[d][0] for _, d, _ in migrations],
        DEST_LON: [city_coords[d][1] for _, d, _ in migrations],
        FLOW: [float(f) for _, _, f in migrations],
    }
)

# Plot: reads only df and the constants above
# One quadratic Bezier arc per flow, bent sideways by CURVE_BEND of its length
x0, y0 = df[ORIGIN_LON].to_numpy()[:, None], df[ORIGIN_LAT].to_numpy()[:, None]
x1, y1 = df[DEST_LON].to_numpy()[:, None], df[DEST_LAT].to_numpy()[:, None]
dx, dy = x1 - x0, y1 - y0
cx = (x0 + x1) / 2 - dy * CURVE_BEND
cy = (y0 + y1) / 2 + dx * CURVE_BEND
t = np.linspace(0, 1, CURVE_POINTS)[None, :]
arc_x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t**2 * x1
arc_y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t**2 * y1

flow_min, flow_max = df[FLOW].min(), df[FLOW].max()
share = ((df[FLOW] - flow_min) / (flow_max - flow_min)).to_numpy()[:, None] * np.ones_like(t)
arcs = pd.DataFrame(
    {
        "flow_id": np.repeat(np.arange(len(df)), CURVE_POINTS),
        "x": arc_x.ravel(),
        "y": arc_y.ravel(),
        FLOW: np.repeat(df[FLOW].to_numpy(), CURVE_POINTS),
        "width": (WIDTH_MIN + share * (WIDTH_MAX - WIDTH_MIN)).ravel(),
        "alpha": (ALPHA_LOW + share * (ALPHA_HIGH - ALPHA_LOW)).ravel(),
    }
)

# Cities: every origin and destination once; labels of nearby cities stack in one column
cities = pd.concat(
    [
        df[[ORIGIN, ORIGIN_LAT, ORIGIN_LON]].set_axis(["name", "lat", "lon"], axis=1),
        df[[DEST, DEST_LAT, DEST_LON]].set_axis(["name", "lat", "lon"], axis=1),
    ]
).drop_duplicates("name", ignore_index=True)
cities["label_x"] = cities["lon"] + 3.0
cities["label_y"] = cities["lat"]
for name, (shift_x, shift_y) in LABEL_SHIFT.items():  # keep these labels clear of the arcs leaving their dots
    cities.loc[cities["name"] == name, "label_x"] += shift_x
    cities.loc[cities["name"] == name, "label_y"] += shift_y
for i, city in cities.iterrows():
    near = cities[np.hypot(cities["lon"] - city["lon"], cities["lat"] - city["lat"]) < LABEL_CLUSTER_DEG]
    if len(near) > 1:
        rank = (near["lat"] > city["lat"]).sum()  # 0 = northernmost of its group
        cities.loc[i, "label_x"] = near["lon"].max() + 3.0  # column clear of every dot in the group
        cities.loc[i, "label_y"] = near["lat"].mean() + ((len(near) - 1) / 2 - rank) * LABEL_STEP_DEG

land = pd.concat(
    [pd.DataFrame({"continent": name, "lon": lons, "lat": lats}) for name, (lons, lats) in CONTINENTS.items()],
    ignore_index=True,
)

plot = (
    ggplot()
    + geom_polygon(aes(x="lon", y="lat", group="continent"), data=land, fill=LAND_FILL, color=LAND_COLOR, size=0.3)
    + geom_path(aes(x="x", y="y", group="flow_id", color=FLOW, size="width", alpha="alpha"), data=arcs, lineend="round")
    + geom_point(aes(x="lon", y="lat"), data=cities, color=INK, fill=PAGE_BG, shape="o", size=2.2, stroke=0.6)
    + geom_text(aes(x="label_x", y="label_y", label="name"), data=cities, color=INK, size=8, ha="left")
    + scale_size_identity()
    + scale_alpha_identity()
    + guides(alpha="none", size="none")
    + scale_color_gradientn(
        colors=[c for _, c in SEQ_MARKS],
        values=[p for p, _ in SEQ_MARKS],
        limits=(flow_min, flow_max),
        name="Annual\nmigrants (k)",
    )
    + coord_fixed(ratio=1.3, xlim=(-180, 180), ylim=(-60, 80))
    + labs(title="flowmap-origin-destination · python · plotnine · anyplot.ai", x="Longitude (°)", y="Latitude (°)")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=OCEAN_BG),
        panel_grid_major=element_line(color=INK, size=0.2, alpha=0.08),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=12, color=INK, weight="bold"),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_position="right",
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
