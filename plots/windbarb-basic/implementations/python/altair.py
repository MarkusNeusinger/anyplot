"""anyplot.ai
windbarb-basic: Wind Barb Plot for Meteorological Data
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for every barb and the calm circles
BRAND = "#009E73"

# Constants
STAFF = 0.5  # staff length, as a share of the station spacing
FULL = 0.25  # full barb length
HALF = 0.125  # half barb length
GAP = 0.085  # distance between neighbouring barbs along the staff
PENNANT = 0.15  # pennant width along the staff
CALM_LIMIT = 2.5  # knots; below this a station is drawn as an open circle
VIEW_W, VIEW_H = 545.0, 500.0  # plotting area in chart pixels, so one data unit is as long in x as in y
PAD = 0.75  # room around the outer stations for the longest barbs, in station spacings

# Columns: set these to your table's column names
LON = "Longitude (°E)"  # role: x
LAT = "Latitude (°N)"  # role: y
U_WIND = "Zonal wind u (kt)"  # role: u
V_WIND = "Meridional wind v (kt)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("winds.csv")
# Synthetic surface winds on a 6x5 station grid around a low-pressure centre (counter-clockwise flow)
rng = np.random.default_rng(42)
xx, yy = np.meshgrid(np.linspace(0, 10, 6), np.linspace(45, 53, 5))
dx, dy = xx.ravel() - 4.0, yy.ravel() - 49.0
radius = np.hypot(dx, dy)
core = 1.8  # radius of the strongest winds
tangential = 56.0 * (radius / core) * np.exp(1 - radius / core)
u = -tangential * dy / np.maximum(radius, 1e-9) + rng.normal(0, 1.5, dx.size)
v = tangential * dx / np.maximum(radius, 1e-9) + rng.normal(0, 1.5, dx.size)
# Observed speeds are reported in 5-knot steps, the resolution of the barb notation
speed = np.hypot(u, v)
rounded = np.round(speed / 5) * 5
scale = np.divide(rounded, speed, out=np.zeros_like(speed), where=speed > 0)
df = pd.DataFrame({LON: xx.ravel(), LAT: yy.ravel(), U_WIND: u * scale, V_WIND: v * scale})

# Plot: reads only df and the constants above
wind = df.assign(speed=np.hypot(df[U_WIND], df[V_WIND]))
wind["direction"] = np.degrees(np.arctan2(-wind[U_WIND], -wind[V_WIND])) % 360  # meteorological: from where
calm = wind[wind["speed"] < CALM_LIMIT]

# Barb sizes follow the station spacing, so the notation keeps its proportions on any grid
gaps = np.concatenate([np.diff(np.unique(df[LON])), np.diff(np.unique(df[LAT]))])
cell = gaps.min() if gaps.size else 1.0
staff, full, half, gap, pennant, pad = (c * cell for c in (STAFF, FULL, HALF, GAP, PENNANT, PAD))

# Barbs are built in data units; the isotropic axis domains below keep every direction true on screen
segments, pennants = [], []
for n, row in enumerate(wind[wind["speed"] >= CALM_LIMIT].itertuples(index=False)):
    lon, lat, spd, bearing = row[0], row[1], row.speed, row.direction
    along = np.array([np.sin(np.radians(bearing)), np.cos(np.radians(bearing))])  # towards the wind source
    side = np.array([along[1], -along[0]])  # left when looking the way the wind blows (away from the staff tip)
    origin = np.array([lon, lat])
    tip = origin + along * staff
    meta = {"speed": spd, "direction": bearing, "lon": lon, "lat": lat}
    segments.append({**meta, "x": lon, "y": lat, "x2": tip[0], "y2": tip[1]})

    notation = int(np.round(spd / 5)) * 5  # marks add up to the speed rounded to 5 kt, immune to float noise
    flags, rest = min(notation // 50, 3), notation % 50
    fulls, halves = int(rest // 10), int(rest % 10 >= 5)
    cursor = gap if (flags + fulls == 0) else 0.0  # a lone half barb sits one step in from the tip
    for _ in range(flags):
        a, b = tip - along * cursor, tip - along * (cursor + pennant)
        for k, p in enumerate([a, b, a + side * full]):
            pennants.append({**meta, "id": f"{n}-{cursor:.2f}", "order": k, "x": p[0], "y": p[1]})
        cursor += pennant + gap
    for length in [full] * fulls + [half] * halves:
        base = tip - along * cursor
        end = base + side * length
        segments.append({**meta, "x": base[0], "y": base[1], "x2": end[0], "y2": end[1]})
        cursor += gap
segments, pennants = pd.DataFrame(segments), pd.DataFrame(pennants)

# Equal pixels per data unit on both axes: one scale for x and y, each domain centred on the stations
per_px = max((np.ptp(df[LON]) + 2 * pad) / VIEW_W, (np.ptp(df[LAT]) + 2 * pad) / VIEW_H)
x_mid, y_mid = df[LON].mean(), df[LAT].mean()
x_dom = [x_mid - per_px * VIEW_W / 2, x_mid + per_px * VIEW_W / 2]
y_dom = [y_mid - per_px * VIEW_H / 2, y_mid + per_px * VIEW_H / 2]
x_axis = alt.Axis(values=sorted(df[LON].unique().tolist()), format="d")
y_axis = alt.Axis(values=sorted(df[LAT].unique().tolist()), format="d")
x_enc = alt.X("x:Q", title=LON, scale=alt.Scale(domain=x_dom, nice=False), axis=x_axis)
y_enc = alt.Y("y:Q", title=LAT, scale=alt.Scale(domain=y_dom, nice=False), axis=y_axis)
tooltip = [
    alt.Tooltip("lon:Q", title=LON, format=".0f"),
    alt.Tooltip("lat:Q", title=LAT, format=".0f"),
    alt.Tooltip("speed:Q", title="Wind speed (kt)", format=".0f"),
    alt.Tooltip("direction:Q", title="Direction from (°)", format=".0f"),
]

staffs = (
    alt.Chart(segments)
    .mark_rule(strokeWidth=1.8, strokeCap="round", color=BRAND)
    .encode(x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q", tooltip=tooltip)
)
flags = (
    alt.Chart(pennants)
    .mark_line(interpolate="linear-closed", filled=True, fill=BRAND, stroke=BRAND, strokeWidth=1.2, strokeJoin="miter")
    .encode(x=x_enc, y=y_enc, detail="id:N", order="order:Q", tooltip=tooltip)
)
calm_circles = (
    alt.Chart(calm.assign(x=calm[LON], y=calm[LAT]))
    .mark_point(shape="circle", filled=False, size=260, stroke=BRAND, strokeWidth=2.2, opacity=1)
    .encode(x=x_enc, y=y_enc, tooltip=[alt.Tooltip("x:Q", title=LON), alt.Tooltip("y:Q", title=LAT)])
)

chart = (
    alt.layer(staffs, flags, calm_circles)
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            text="windbarb-basic · python · altair · anyplot.ai",
            subtitle="Half barb = 5 kt  |  Full barb = 10 kt  |  ▲ Pennant = 50 kt  |  ○ Calm < 2.5 kt",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke="transparent")
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=14,
        titleFontSize=16,
    )
    .configure_title(color=INK, subtitleColor=INK_SOFT, fontSize=17, subtitleFontSize=13, anchor="middle")
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
