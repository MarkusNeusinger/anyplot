"""anyplot.ai
windbarb-basic: Wind Barb Plot for Meteorological Data
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: every glyph is one series in the first position
BRAND = "#009E73"
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
CALM_KT = 2.5  # winds below this speed are drawn as an open circle without a staff
STAFF, BSPC, BFULL, BHALF = 96, 18, 48, 24  # barb geometry in canvas pixels at full size
MIN_STROKE = 6  # line width in canvas pixels
PITCH_REF_PX = 150  # station spacing at which the glyphs keep full size
CALM_R = 14  # radius of the calm circle in canvas pixels

# Columns: set these to your table's column names
LONGITUDE = "Longitude"  # role: x
LATITUDE = "Latitude"  # role: y
U_WIND = "Zonal wind u (kt)"  # role: u
V_WIND = "Meridional wind v (kt)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("winds.csv")
# Synthetic surface winds on a 12 x 7 station grid around a low centred on 100°W, 40°N
np.random.seed(42)
lon_g, lat_g = np.meshgrid(np.linspace(-125, -70, 12), np.linspace(25, 55, 7))
slons, slats = lon_g.ravel(), lat_g.ravel()
dist = np.hypot(slons + 100.0, slats - 40.0) / 5.0  # distance from the low in station spacings
from_dir = (
    np.degrees(np.arctan2(slons + 100.0, slats - 40.0) + math.pi / 2) + np.random.normal(0, 6, slons.size)
) % 360
# Winds peak near 60 kt on the ring around the low and fade to 5-15 kt toward the western and eastern edges
speed = np.maximum(60 * (dist / 1.2) * np.exp(1 - dist / 1.2), 5)
speed[dist == 0] = 1.5  # the low's own station is calm
df = pd.DataFrame(
    {
        LONGITUDE: slons,
        LATITUDE: slats,
        U_WIND: -speed * np.sin(np.radians(from_dir)),
        V_WIND: -speed * np.cos(np.radians(from_dir)),
    }
)


# Plot: reads only df and the constants above
speed_kt = np.hypot(df[U_WIND], df[V_WIND])
from_deg = np.degrees(np.arctan2(-df[U_WIND], -df[V_WIND])) % 360
winds = [w for w in zip(df[LONGITUDE], df[LATITUDE], speed_kt, from_deg, strict=True) if not np.isnan(w).any()]

lons = sorted(df[LONGITUDE].dropna().unique())
lats = sorted(df[LATITUDE].dropna().unique())
lon_pad, lat_pad = 4, 4
KEY_SAMPLES = [(5, "5 kt"), (10, "10 kt"), (20, "20 kt"), (50, "50 kt"), (0, f"Calm (<{CALM_KT} kt)")]
key_lat = min(lats) - 9  # the key row sits below the station grid, inside the plot

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(BRAND, BRAND, BRAND),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_label_font_size=40,
    value_colors=(INK, INK, INK),
    stroke_width=MIN_STROKE,
    stroke_opacity="1",
    opacity="1",
)
config = {
    "style": custom_style,
    "width": 3200,
    "height": 1800,
    "title": "windbarb-basic · python · pygal · anyplot.ai",
    "x_title": LONGITUDE,
    "y_title": LATITUDE,
    "show_dots": True,
    "show_legend": False,
    "show_x_guides": True,
    "show_y_guides": True,
    "allow_interruptions": True,
    "xrange": (min(lons) - lon_pad, max(lons) + lon_pad),
    "range": (key_lat - 5, max(lats) + lat_pad),
    "x_labels": [float(lon) for lon in lons],
    "y_labels": [float(lat) for lat in lats],
    "x_value_formatter": lambda lon: f"{abs(lon):.0f}°{'W' if lon < 0 else 'E'}",
    "value_formatter": lambda lat: f"{abs(lat):.0f}°{'N' if lat >= 0 else 'S'}",
}

# The axes depend on the ranges and labels, not on the series, so a probe chart gives pygal's own
# data-to-pixel scale before the glyphs are built (pixels per degree; y is negative: pixel rows grow downward)
probe = pygal.XY(**config)
probe.add("stations", [(lon, lat) for lon in lons for lat in lats])
probe.setup()  # lays out the axes and builds probe.view without drawing a file
px_x, px_y = probe.view.x(1) - probe.view.x(0), probe.view.y(1) - probe.view.y(0)

# Glyphs shrink when the station grid gets denser, so neighbors never touch
pitch = min(np.diff(lons).min(initial=np.inf) * abs(px_x), np.diff(lats).min(initial=np.inf) * abs(px_y))
k = min(1.0, pitch / PITCH_REF_PX)
staff, bspc, bfull, bhalf = STAFF * k, BSPC * k, BFULL * k, BHALF * k

# Key row below the grid: one sample barb per entry, with its label
key_xs = np.linspace(min(lons), max(lons) - 8, len(KEY_SAMPLES))
glyphs = [(lon, lat, spd, dirn) for lon, lat, spd, dirn in winds]
key_glyphs = [(x, key_lat, spd, 0.0) for x, (spd, _) in zip(key_xs, KEY_SAMPLES, strict=True)]

barb_points, key_points = [], []
for target, group in ((barb_points, glyphs), (key_points, key_glyphs)):
    for lon, lat, spd, dirn in group:
        # Pixel-space offsets from the station, converted to degrees through pygal's own scale
        pt = lambda dx, dy, lon=lon, lat=lat: (lon + dx / px_x, lat + dy / px_y)  # noqa: E731
        if spd < CALM_KT:
            ring = [pt(CALM_R * k * math.cos(a), CALM_R * k * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)]
            target += ring + [None]
            continue
        dr = math.radians(dirn)
        sdx, sdy = math.sin(dr), -math.cos(dr)  # unit vector (pixels) from the station toward the wind's origin
        bpx, bpy = -sdy, sdx  # feathers on the left of the staff (Northern Hemisphere)
        n50, rest = divmod(round(spd / 5) * 5, 50)
        n10, n5 = divmod(rest, 10)
        n5 //= 5
        path = [pt(0, 0), pt(sdx * staff, sdy * staff)]
        pos = 0.0
        for count, length in ((n50, None), (n10, bfull), (n5, bhalf)):
            for _ in range(count):
                bx, by = sdx * (staff - pos), sdy * (staff - pos)
                if length is None:  # pennant: triangle outline plus a fan of strokes to fill it
                    tip = (bx + bpx * bfull, by + bpy * bfull)
                    base = (bx - sdx * bspc, by - sdy * bspc)
                    fan = [(bx + (base[0] - bx) * t, by + (base[1] - by) * t) for t in np.linspace(0, 1, 4)]
                    for fx, fy in fan:
                        path += [pt(*tip), pt(fx, fy)]
                    path += [pt(bx, by)]
                else:
                    path += [pt(bx + bpx * length, by + bpy * length), pt(bx, by)]
                pos += bspc
        path += [pt(sdx * staff, sdy * staff), pt(0, 0)]
        target += path + [None]

stroke = {"stroke-linecap": "round", "stroke-linejoin": "round"}
chart = pygal.XY(print_labels=True, **config)
chart.add("wind barbs", barb_points, stroke_style=stroke, show_dots=False)
chart.add("key", key_points, stroke_style=stroke, show_dots=False)
# One labelled point under each key glyph carries its text
chart.add(
    "key labels",
    [{"value": (x, key_lat - 4.2), "label": label} for x, (_, label) in zip(key_xs, KEY_SAMPLES, strict=True)],
    stroke=False,
    dots_size=0.1,
)
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
