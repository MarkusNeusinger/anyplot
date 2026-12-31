"""anyplot.ai
windbarb-basic: Wind Barb Plot for Meteorological Data
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import math
import os
import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: a single series here, so the first position only
BRAND = "#009E73"
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
CALM_KT = 2.5  # winds below this speed are drawn as an open circle without a staff
STAFF, BSPC, BFULL, BHALF = 96, 18, 48, 24  # barb geometry in canvas pixels at full size
MIN_STROKE = 6  # line width in canvas pixels
PITCH_REF_PX = 150  # station spacing at which the glyphs keep full size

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
KEY_SAMPLES = [(5, "5 kt"), (10, "10 kt"), (20, "20 kt"), (50, "50 kt"), (0, f"Calm (<{CALM_KT} kt)")]


custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=40,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title="windbarb-basic · python · pygal · anyplot.ai",
    x_title=LONGITUDE,
    y_title=LATITUDE,
    show_dots=False,
    stroke=False,
    show_legend=False,
    show_x_guides=True,
    show_y_guides=True,
    margin_bottom=150,
    xrange=(min(lons) - 4, max(lons) + 4),
    range=(min(lats) - 4, max(lats) + 4),
    x_value_formatter=lambda lon: f"{abs(lon):.0f}°{'W' if lon < 0 else 'E'}",
    value_formatter=lambda lat: f"{abs(lat):.0f}°{'N' if lat >= 0 else 'S'}",
)
# Two corner points set the axis range; their dots are hidden
chart.add("range", [(min(lons), min(lats)), (max(lons), max(lats))])
chart.x_labels = [float(lon) for lon in lons]
chart.y_labels = [float(lat) for lat in lats]


svg = chart.render().decode()
# Pixel maps: the plot box and the guide lines pygal drew at the tick values give the linear data-to-pixel fit
box_left, box_top = (float(v) for v in re.search(r'translate\(([\d.]+), ([\d.]+)\)" class="plot"', svg).groups())
plot_w, plot_h = (
    float(v) for v in re.search(r'class="plot">\s*<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)"', svg).groups()
)
gx = [float(v) for v in re.findall(r'<path d="M([\d.]+) [\d.]+ v[\d.]+"', svg)]
gx = [v for v in gx if 1 < v < plot_w - 1]
gy = [float(v) for v in re.findall(r'<path d="M[\d.]+ ([\d.]+) h[\d.]+"', svg)]
gy = [v for v in gy if 1 < v < plot_h - 1]
fit_x = np.polyfit(lons, gx, 1)
fit_y = np.polyfit(lats, gy, 1)

# Glyphs shrink when the station grid gets denser, so neighbors never touch
pitch = min(
    np.diff(np.polyval(fit_x, lons)).min(initial=np.inf), np.abs(np.diff(np.polyval(fit_y, lats))).min(initial=np.inf)
)
k = min(1.0, pitch / PITCH_REF_PX)
staff, bspc, bfull, bhalf = STAFF * k, BSPC * k, BFULL * k, BHALF * k
sw = max(MIN_STROKE, MIN_STROKE * k)
glyphs = [(np.polyval(fit_x, lon), np.polyval(fit_y, lat), spd, dirn) for lon, lat, spd, dirn in winds]
# Key row below the plot area: sample barbs plus the calm circle, with a label each
key_step = plot_w / len(KEY_SAMPLES)
key_y = plot_h + 232
glyphs += [(j * key_step, key_y, spd, 0.0) for j, (spd, _) in enumerate(KEY_SAMPLES)]
parts = []
for cx, cy, spd, dirn in glyphs:
    if spd < CALM_KT:
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{14 * k:.1f}" fill="none" stroke="{BRAND}" stroke-width="{sw}"/>'
        )
        continue
    parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{sw * 1.2:.1f}" fill="{BRAND}"/>')
    dr = math.radians(dirn)
    sdx, sdy = math.sin(dr), -math.cos(dr)  # unit vector from the station toward the wind's origin
    xt, yt = cx + sdx * staff, cy + sdy * staff
    parts.append(
        f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{xt:.1f}" y2="{yt:.1f}" '
        f'stroke="{BRAND}" stroke-width="{sw}" stroke-linecap="round"/>'
    )
    bpx, bpy = -sdy, sdx  # feathers on the left of the staff (Northern Hemisphere)
    n50, rest = divmod(round(spd / 5) * 5, 50)
    n10, n5 = divmod(rest, 10)
    n5 //= 5
    pos = 0.0
    for count, length in ((n50, None), (n10, bfull), (n5, bhalf)):
        for _ in range(count):
            bx, by = xt - sdx * pos, yt - sdy * pos
            if length is None:  # pennant: filled triangle
                pts = f"{bx:.1f},{by:.1f} {bx + bpx * bfull:.1f},{by + bpy * bfull:.1f} {bx - sdx * bspc:.1f},{by - sdy * bspc:.1f}"
                parts.append(f'<polygon points="{pts}" fill="{BRAND}"/>')
            else:
                parts.append(
                    f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx + bpx * length:.1f}" y2="{by + bpy * length:.1f}" '
                    f'stroke="{BRAND}" stroke-width="{sw}" stroke-linecap="round"/>'
                )
            pos += bspc
for j, (_, label) in enumerate(KEY_SAMPLES):
    parts.append(
        f'<text x="{j * key_step + 70:.1f}" y="{key_y + 8:.1f}" fill="{INK_MUTED}" '
        f'font-size="{custom_style.legend_font_size}" font-family="monospace">{label.replace("<", "&lt;")}</text>'
    )
layer = f'<g id="wind-barbs" transform="translate({box_left}, {box_top})">{"".join(parts)}</g>'
svg = svg.replace("</svg>", layer + "</svg>")
cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
