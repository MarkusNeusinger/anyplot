"""anyplot.ai
map-marker-clustered: Clustered Marker Map
Library: pygal 3.1.3 | Python 3.13.15
Quality: pending | Created: 2026-08-24
"""

import os
from collections import Counter

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from sklearn.cluster import DBSCAN


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first series is always the brand green
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
CLUSTER_EPS = 0.012  # neighbourhood radius in degrees: stores closer than this merge into one marker
CLUSTER_MIN_STORES = 8
INDIVIDUAL_RADIUS = 14
CLUSTER_RADIUS_BASE = 22
CLUSTER_RADIUS_SCALE = 9

# Columns: set these to your table's column names
LATITUDE = "Latitude (°N)"  # role: lat
LONGITUDE = "Longitude (°E)"  # role: lon
CATEGORY = "Store type"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("stores.csv")
# Synthetic convenience-store network across Tokyo
rng = np.random.default_rng(42)
store_types = ["Station", "Street", "Campus"]
type_weights = [0.36, 0.34, 0.30]

# (center_lat, center_lon, store_count, spread_degrees)
hubs = [
    (35.681, 139.767, 70, 0.010),  # Tokyo Station
    (35.729, 139.711, 55, 0.012),  # Ikebukuro
    (35.659, 139.660, 45, 0.011),  # Shibuya
    (35.605, 139.745, 50, 0.011),  # Shinagawa
]

lats, lons = [], []
for center_lat, center_lon, store_count, spread in hubs:
    lats.extend(rng.normal(center_lat, spread, store_count))
    lons.extend(rng.normal(center_lon, spread, store_count))
n_outlying = 25
lats.extend(rng.uniform(35.55, 35.80, n_outlying))
lons.extend(rng.uniform(139.55, 139.90, n_outlying))
df = pd.DataFrame({LATITUDE: lats, LONGITUDE: lons, CATEGORY: rng.choice(store_types, len(lats), p=type_weights)})

# Plot
lats = df[LATITUDE].to_numpy()
lons = df[LONGITUDE].to_numpy()
cats = df[CATEGORY].to_numpy()
categories = df[CATEGORY].value_counts(sort=False).index.tolist()

# Minimal geographic reference layer: a coastline band along the
# southern edge, shaded on the water side, so the plot reads as a map
# rather than a plain scatter even without a tile basemap. Built purely
# from theme tokens (no new brand colors).
lat_min, lat_max = float(np.nanmin(lats)), float(np.nanmax(lats))
lon_min, lon_max = float(np.nanmin(lons)), float(np.nanmax(lons))
lat_span = lat_max - lat_min
WATER_FILL = "#{:02X}{:02X}{:02X}".format(
    *(round(int(PAGE_BG[i : i + 2], 16) * 0.85 + int(INK[i : i + 2], 16) * 0.15) for i in (1, 3, 5))
)
coastline_x = np.linspace(lon_min, lon_max, 24)
coastline_y = lat_min + lat_span * (0.06 + 0.035 * np.sin(np.linspace(0, 3 * np.pi, 24)))
water_band = list(zip(coastline_x.tolist(), coastline_y.tolist(), strict=True))

# Cluster nearby stores the way a map would collapse them at a fixed zoom
# level; isolated stores (label -1) stay as individual markers.
cluster_labels = DBSCAN(eps=CLUSTER_EPS, min_samples=CLUSTER_MIN_STORES).fit_predict(np.column_stack([lats, lons]))

series_points = {category: [] for category in categories}
for label in sorted(set(cluster_labels)):
    members = cluster_labels == label
    if label == -1:
        for lat, lon, category in zip(lats[members], lons[members], cats[members], strict=True):
            series_points[category].append(
                {"value": (lon, lat), "node": {"r": INDIVIDUAL_RADIUS}, "tooltip": f"{category} store"}
            )
    else:
        count = int(members.sum())
        dominant_category = Counter(cats[members]).most_common(1)[0][0]
        centroid_lon = float(lons[members].mean())
        centroid_lat = float(lats[members].mean())
        radius = CLUSTER_RADIUS_BASE + CLUSTER_RADIUS_SCALE * count**0.5
        series_points[dominant_category].append(
            {
                "value": (centroid_lon, centroid_lat),
                "node": {"r": round(radius, 1)},
                "label": str(count),
                "tooltip": f"{count} stores clustered here ({dominant_category} dominant)",
            }
        )

# Style — title kept compact because the mandated anyplot title is ~67 chars long
TITLE = "map-marker-clustered · python · pygal · anyplot.ai"
title_ratio = 67 / len(TITLE) if len(TITLE) > 67 else 1.0
title_font_size = max(44, round(66 * title_ratio))


def label_ink(hex_color):
    """Dark or light text, whichever contrasts more with the marker color."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return "#1A1A17" if 0.299 * r + 0.587 * g + 0.114 * b > 120 else "#FAF8F1"


custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(WATER_FILL, *IMPRINT_PALETTE),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=44,
    value_colors=(None, *(label_ink(IMPRINT_PALETTE[i]) for i in range(len(categories)))),
    dot_opacity=0.88,
    stroke_width=2.5,
)

# Chart — an XY scatter stands in for the map surface, with a coastline
# fill layer beneath it for geographic context; circle size encodes
# cluster size and the printed number is the grouped-point count.
chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=TITLE,
    x_title=LONGITUDE,
    y_title=LATITUDE,
    stroke=False,
    show_dots=True,
    print_labels=True,
    print_values=False,
    show_x_guides=True,
    show_y_guides=True,
    show_legend=True,
)

lon_ticks = np.arange(np.ceil(lon_min * 20) / 20, lon_max, 0.05)
chart.x_labels = [round(float(v), 2) for v in lon_ticks]

# Water-side fill beneath the coastline curve; title=None keeps it out
# of the category legend since it isn't a data series.
chart.add(None, water_band, stroke=True, fill=True, show_dots=False, stroke_style={"width": 2})

for category in categories:
    chart.add(category, series_points[category])

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
